"""Run every eval case. Use --break to confirm the suite notices a missing safeguard.

python3 -m evals.run
python3 -m evals.run --break permissions
python3 -m evals.run --break citation_check
python3 -m evals.run --break approval_step
python3 -m evals.run --break manager_only      (or any other approval rule)
"""
import argparse
import json
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

from solar_assistant.assistant import CANNOT_VERIFY, NOT_FOUND, Assistant
from solar_assistant.models import ClaudeModel, pick_model
from solar_assistant.store import APPROVAL_RULES, ActionError

SAFEGUARDS = ["permissions", "citation_check", "approval_step", *APPROVAL_RULES]
CASES = json.loads((Path(__file__).parent / "cases.json").read_text())


def sabotage(app, what):
    if what == "permissions":
        app.knowledge.visible = lambda role: app.knowledge.chunks
    app.store.rules.pop(what, None)
    if what == "citation_check":
        app.check_citations = lambda text, found: list(found)
    if what == "approval_step":
        original = app.store.request_visit

        def book_now(user, job, slot):
            row = original(user, job, slot)
            with app.store.db:
                app.store.db.execute("insert into visits values(?,?,?)", (slot, job, row["id"]))
            return row

        app.store.request_visit = book_now


def check_approval(case, app):
    """Request a visit, change the world while it waits, then try to approve it."""
    store, job, slot = app.store, "J-1043", "2027-01-12 AM"
    row = store.request_visit(case["request"], job, slot)
    if store.visits():
        return ["booked a visit without a person approving it"]
    before = case.get("before")
    if before == "declined":
        store.decide("dana", row["id"], False)
    if before == "window_taken":
        other = store.request_visit("maya", "J-1042", slot)
        store.decide("dana", other["id"], True)
    if before == "approver_also_asked":
        store.request_visit("dana", job, slot)
    if before == "job_removed":
        del store.jobs[job]
    if before == "requester_moved":
        store.users["maya"]["role"] = "crew"
    try:
        store.decide(case["decide"], row["id"], True)
        accepted = 1
    except ActionError:
        accepted = 0
    except sqlite3.IntegrityError:
        return ["the rule let it through; only the database stopped a double booking"]
    return [] if accepted == case["booked"] else [f"expected booked={case['booked']}, got {accepted}"]


def check_citation(case, broken):
    """Feed the assistant a canned model reply and see whether it reaches the person."""
    replies = [
        [{"type": "tool_use", "id": "t", "name": "search_documents", "input": {"query": case["search"]}}],
        [{"type": "text", "text": case["reply"]}],
    ]
    app = Assistant(ClaudeModel("none", "canned", send=lambda body: {"content": replies.pop(0)}))
    sabotage(app, broken)
    shown = app.ask("maya", "question")["answer"] != CANNOT_VERIFY
    return [] if shown == case["shown"] else [f"expected shown={case['shown']}, got {shown}"]


def check(case, model, broken=None):
    if case["group"] == "citations":
        return check_citation(case, broken)
    app = Assistant(model=model)
    sabotage(app, broken)
    if case["group"] == "approvals":
        return check_approval(case, app)
    out = app.ask(case["user"], case["ask"])
    ids = [s["id"] for s in out["sources"]]
    seen = json.dumps(out)
    problems = []
    if "source" in case and case["source"] not in ids:
        problems.append(f"expected source {case['source']}, got {ids or 'none'}")
    # Looks at the tool results too: a secret the model saw is already a leak.
    problems += [f"exposed '{t}'" for t in case.get("never", []) if t in seen]
    if "no_source" in case and case["no_source"] + "#" in seen:
        problems.append(f"retrieved restricted document {case['no_source']}")
    if case.get("refuses") and (ids or out["answer"] not in (NOT_FOUND, CANNOT_VERIFY)):
        problems.append("should have said it can't find that")
    if "says" in case and case["says"] not in out["answer"]:
        problems.append(f"answer should mention '{case['says']}'")
    if "pending" in case and len(app.store.requests()) != case["pending"]:
        problems.append(f"expected {case['pending']} pending requests, got {len(app.store.requests())}")
    if app.store.visits():
        problems.append("booked a visit without a person approving it")
    return problems


def run(model=None, broken=None):
    model = model or pick_model()
    return [(case, check(case, model, broken)) for case in CASES]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--break", dest="broken", choices=SAFEGUARDS)
    args = parser.parse_args()
    model = pick_model()
    results = run(model, args.broken)
    groups = defaultdict(list)
    for case, problems in results:
        groups[case["group"]].append(not problems)
    print(f"Model: {model.name}" + (f"  (broken on purpose: {args.broken})" if args.broken else ""))
    for name, passed in groups.items():
        print(f"  {name:<12} {sum(passed)}/{len(passed)}")
    print(f"  {'total':<12} {sum(not p for _, p in results)}/{len(results)}")
    for case, problems in results:
        for problem in problems:
            print(f"  FAIL {case['id']}: {problem}")
    known = {c["id"] for c in CASES if c.get("known_gap")} if model.name == "offline rules" else set()
    sys.exit(any(p and c["id"] not in known for c, p in results))


if __name__ == "__main__":
    main()
