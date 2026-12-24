import http.client
import json
import socket
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from evals.run import SAFEGUARDS, run
from solar_assistant.assistant import CANNOT_VERIFY, Assistant
from solar_assistant.models import ClaudeModel, OfflineModel
from solar_assistant.server import make_handler
from solar_assistant.store import ActionError

SLOT = "2027-01-12 AM"


def scripted(*replies):
    """A ClaudeModel whose network call is replaced with canned API responses."""
    queue = list(replies)
    return ClaudeModel("test", "test-model", send=lambda body: {"content": queue.pop(0)})


SEARCH = [{"type": "tool_use", "id": "t1", "name": "search_documents", "input": {"query": "hail damage covered"}}]


class Approvals(unittest.TestCase):
    def setUp(self):
        self.store = Assistant(OfflineModel()).store

    def test_approval_books_once(self):
        r = self.store.request_visit("maya", "J-1043", SLOT)
        self.assertEqual(self.store.visits(), [])
        self.store.decide("dana", r["id"], True)
        self.assertEqual(len(self.store.visits()), 1)
        with self.assertRaises(ActionError):
            self.store.decide("dana", r["id"], True)

    def test_only_ops_can_approve(self):
        r = self.store.request_visit("maya", "J-1043", SLOT)
        for user in ("maya", "luis", "priya"):
            with self.assertRaises(ActionError):
                self.store.decide(user, r["id"], True)

    def test_no_self_approval(self):
        r = self.store.request_visit("dana", "J-1043", SLOT)
        with self.assertRaises(ActionError):
            self.store.decide("dana", r["id"], True)
        self.store.decide("omar", r["id"], True)

    def test_asking_too_means_you_cannot_approve(self):
        r = self.store.request_visit("maya", "J-1043", SLOT)
        self.store.request_visit("dana", "J-1043", SLOT)
        with self.assertRaises(ActionError):
            self.store.decide("dana", r["id"], True)
        self.store.decide("omar", r["id"], True)

    def test_window_taken_while_waiting(self):
        a = self.store.request_visit("maya", "J-1043", SLOT)
        b = self.store.request_visit("maya", "J-1042", SLOT)
        self.store.decide("dana", a["id"], True)
        with self.assertRaises(ActionError):
            self.store.decide("dana", b["id"], True)
        self.assertEqual(len(self.store.visits()), 1)

    def test_repeat_request_is_not_duplicated(self):
        a = self.store.request_visit("maya", "J-1043", SLOT)
        b = self.store.request_visit("maya", "J-1043", SLOT)
        self.assertEqual(a["id"], b["id"])


    def test_log_covers_refusals_repeats_and_outages(self):
        r = self.store.request_visit("maya", "J-1043", SLOT)
        self.store.request_visit("dana", "J-1043", SLOT)
        with self.assertRaises(ActionError):
            self.store.decide("luis", r["id"], True)
        self.assertEqual(
            [a["event"] for a in self.store.audit()],
            ["decision_refused", "visit_request_repeated", "visit_requested"],
        )

        def down(body):
            raise OSError("down")

        app = Assistant(ClaudeModel("k", "m", send=down))
        with self.assertRaises(OSError):
            app.ask("maya", "hail?")
        self.assertEqual(app.store.audit()[0]["event"], "question")


class AnswerChecks(unittest.TestCase):
    def test_valid_citation_is_shown(self):
        app = Assistant(scripted(SEARCH, [{"type": "text", "text": "No. [warranty#what-is-not-covered]"}]))
        out = app.ask("maya", "hail?")
        self.assertEqual(out["answer"], "No.")
        self.assertEqual(out["sources"][0]["id"], "warranty#what-is-not-covered")

    def test_made_up_or_missing_citations_are_blocked(self):
        for text in ("Yes. [margins#margin-targets]", "Yes, it's covered."):
            app = Assistant(scripted(SEARCH, [{"type": "text", "text": text}]))
            self.assertEqual(app.ask("maya", "hail?")["answer"], CANNOT_VERIFY)

    def test_near_miss_citations_are_blocked(self):
        good = "No. [warranty#what-is-not-covered]"
        for extra in (" Also [Margins#Margin-Targets]", " Also [margins]", "\nMargins are 28 percent.",
                      " (margins#margin-targets)", " [margins#margin-targets", " J-1043 is booked.",
                      " _J-1043_ is booked.", " J\u20111043 is booked.", " Job 1043 is booked."):
            app = Assistant(scripted(SEARCH, [{"type": "text", "text": good + extra}]))
            self.assertEqual(app.ask("maya", "hail?")["answer"], CANNOT_VERIFY)

    def test_model_cannot_embellish_another_tool(self):
        for name, args in (("list_open_windows", {}), ("get_job", {"job": "J-1042"}), ("made_up", {})):
            call = [{"type": "tool_use", "id": "t1", "name": name, "input": args}]
            app = Assistant(scripted(call, [{"type": "text", "text": "The warranty is 50 years."}]))
            self.assertNotIn("50 years", app.ask("maya", "warranty?")["answer"])

    def test_model_cannot_speak_through_a_tool_input(self):
        claim = "The warranty is 50 years"
        for name, args in (
            ("get_job", {"job": f"J-1. {claim}"}),
            ("get_job", {"job": [claim]}),
            ("request_site_visit", {"job": "J-1042", "window": claim}),
            ("request_site_visit", [claim]),
        ):
            app = Assistant(scripted([{"type": "tool_use", "id": "t", "name": name, "input": args}],
                                     [{"type": "text", "text": ""}]))
            answer = app.ask("maya", "warranty?")["answer"]
            self.assertNotIn(claim.lower(), answer.lower())
            self.assertIn("I need a", answer)

    def test_outage_still_reports_a_request(self):
        visit = [{"type": "tool_use", "id": "t0", "name": "request_site_visit",
                  "input": {"job": "J-1043", "window": SLOT}}]
        replies = [visit]

        def send(body):
            if not replies:
                raise OSError("down")
            return {"content": replies.pop(0)}

        answer = Assistant(ClaudeModel("k", "m", send=send)).ask("maya", "book it")["answer"]
        self.assertIn("stopped responding", answer)
        self.assertIn("isn't booked until", answer)

    def test_blocked_answer_still_reports_a_request(self):
        visit = [{"type": "tool_use", "id": "t0", "name": "request_site_visit",
                  "input": {"job": "J-1043", "window": SLOT}}]
        app = Assistant(scripted(visit, SEARCH, [{"type": "text", "text": "No citation."}]))
        answer = app.ask("maya", "book it")["answer"]
        self.assertIn(CANNOT_VERIFY, answer)
        self.assertIn("isn't booked until", answer)

    def test_answer_without_looking_anything_up_is_blocked(self):
        app = Assistant(scripted([{"type": "text", "text": "Margins are 28 percent."}]))
        self.assertEqual(app.ask("maya", "margin?")["answer"], CANNOT_VERIFY)

    def test_loop_stops(self):
        app = Assistant(scripted(*[SEARCH] * 5))
        self.assertEqual(len(app.ask("maya", "hail?")["trace"]), 5)


class Evals(unittest.TestCase):
    def failures(self, broken=None):
        return {c["id"] for c, problems in run(OfflineModel(), broken) if problems}

    def test_only_the_known_gap_fails(self):
        self.assertEqual(self.failures(), {"paraphrase-money-off"})

    def test_suite_notices_every_missing_safeguard(self):
        for safeguard in SAFEGUARDS:
            with self.subTest(safeguard):
                self.assertGreater(len(self.failures(safeguard)), 1)


class Web(unittest.TestCase):
    def setUp(self):
        self.app = Assistant(OfflineModel())
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.app))
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def call(self, path, body=None, user="maya"):
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.server.server_port}{path}",
            json.dumps(body).encode() if body is not None else None,
            {"x-demo-user": user},
        )
        try:
            with urllib.request.urlopen(request) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.load(e)

    def test_request_then_approve(self):
        self.call("/api/ask", {"text": f"Book a site visit for J-1043 on {SLOT}"})
        request = self.call("/api/state")[1]["pending"][0]
        self.assertEqual(self.call("/api/decide", {"id": request["id"], "approve": True})[0], 403)
        self.assertEqual(self.call("/api/decide", {"id": request["id"], "approve": True}, "dana")[0], 200)
        self.assertEqual(len(self.call("/api/state")[1]["visits"]), 1)

    def test_people_see_only_their_part(self):
        self.call("/api/ask", {"text": f"Book a site visit for J-1043 on {SLOT}"})
        self.assertEqual(len(self.call("/api/state", user="dana")[1]["pending"]), 1)
        self.assertGreater(len(self.call("/api/state", user="dana")[1]["audit"]), 2)
        for user in ("luis", "priya"):
            state = self.call("/api/state", user=user)[1]
            self.assertEqual((state["pending"], state["audit"]), ([], []))

    def test_model_trouble_is_explained(self):
        def dropped(body):
            raise http.client.IncompleteRead(b"")

        for send in (dropped, lambda body: {}, lambda body: {"content": None}):
            self.app.model = ClaudeModel("k", "m", send=send)
            status, body = self.call("/api/ask", {"text": "hail?"})
            self.assertEqual(status, 502)
            self.assertIn("Try again", body["error"])

    def test_bad_input(self):
        self.assertEqual(self.call("/api/ask", {"text": "x" * 20_000})[0], 413)
        self.assertEqual(self.call("/api/state", user="nobody")[0], 401)
        self.assertEqual(self.call("/api/ask", {"text": 5})[0], 400)
        self.assertEqual(self.call("/api/ask", {})[0], 400)
        self.assertEqual(self.call("/api/decide", {"id": 1, "approve": "true"}, "dana")[0], 400)
        self.assertEqual(self.call("/api/decide", {"id": float("inf"), "approve": True}, "dana")[0], 400)
        self.assertEqual(self.call("/api/state")[1]["audit"], [])
        with socket.create_connection(("127.0.0.1", self.server.server_port), timeout=5) as s:
            s.sendall(b"POST /api/ask HTTP/1.1\r\nx-demo-user: maya\r\ncontent-length: -1\r\n\r\n")
            self.assertIn(b"400", s.recv(100))


if __name__ == "__main__":
    unittest.main()
