"""The agent loop, plus a check on the answer before anyone sees it."""
import http.client
import json
import re
from pathlib import Path

from .knowledge import Knowledge, load
from .models import pick_model
from .store import Store
from .tools import SPECS, Tools, describe

DATA = Path(__file__).parent.parent / "data"
CITATION = re.compile(r"\[([a-z0-9-]+#[a-z0-9-]+)\]")
# Left over after real citations are removed: a malformed citation, or a claim about a specific job.
NOT_ALLOWED = re.compile(r"[\[\]#]|(?<![a-z])j(ob)?[\W_]{0,3}\d", re.I)
# Can't connect, dropped partway, or a reply that isn't in the expected shape.
MODEL_ERRORS = (OSError, http.client.HTTPException, ValueError, KeyError, TypeError)
OUTAGE = "The AI model stopped responding before it finished."
KNOWN_TOOLS = {spec["name"] for spec in SPECS}
NOT_FOUND = "I can't find that in the documents you have access to."
CANNOT_VERIFY = "I couldn't back that answer up with a document you can access, so I'm not going to guess."


class Assistant:
    def __init__(self, model=None, db=":memory:", max_steps=5):
        company = json.loads((DATA / "company.json").read_text())
        self.knowledge = Knowledge(load(DATA / "docs"))
        self.store = Store(company, db)
        self.tools = Tools(self.knowledge, self.store)
        self.model = model or pick_model()
        self.max_steps = max_steps

    def ask(self, user, text):
        messages = [{"role": "user", "content": text}]
        trace, found = [], {}
        text_out = ""
        self.store.log(user, "question", text=text)
        outage = False
        for _ in range(self.max_steps):
            try:
                turn = self.model.reply(messages, SPECS)
            except MODEL_ERRORS:
                if not trace:
                    raise
                outage = True  # something may already have happened, so still report it below
                break
            calls = turn.get("calls") or []
            if not calls:
                text_out = turn["text"]
                break
            messages.append(
                {
                    "role": "assistant",
                    "content": turn.get("raw") or [{"type": "tool_use", **c} for c in calls],
                }
            )
            results = []
            for call in calls:
                result = self.tools.run(user, call["name"], call["input"])
                for hit in result.get("results", []):
                    found[hit["id"]] = hit
                trace.append({"tool": call["name"], "input": call["input"], "result": result})
                results.append(
                    {"type": "tool_result", "tool_use_id": call["id"], "content": json.dumps(result)}
                )
            messages.append({"role": "user", "content": results})

        # Facts from other tools are worded by code, from checked values, and always shown.
        facts = [
            describe(t["result"])
            for t in trace
            if t["tool"] in KNOWN_TOOLS and t["tool"] != "search_documents"
        ]
        cited = self.check_citations(text_out, found)
        if cited:
            outcome, parts = "sourced", [CITATION.sub("", text_out).strip()]
        elif outage:
            outcome, parts = "outage", [OUTAGE]
        elif found or not trace:
            outcome, parts = "blocked", [CANNOT_VERIFY]
        elif facts:
            outcome, parts = "facts", []
        else:
            outcome, parts = "not_found", [NOT_FOUND]
        # The answer's text stays out of the log: managers read it, and may not be allowed to see it.
        self.store.log(
            user, "answer", outcome=outcome, tools=[t["tool"] for t in trace], cited=cited
        )
        return {
            "answer": "\n".join(parts + list(dict.fromkeys(facts))),
            "sources": [found[c] for c in cited],
            "trace": trace,
        }

    @staticmethod
    def check_citations(text, found):
        """Return the sources only if every paragraph cites one that was really retrieved."""
        cited = []
        for paragraph in filter(str.strip, text.splitlines()):
            ids = CITATION.findall(paragraph)
            rest = CITATION.sub("", paragraph)
            if not ids or any(i not in found for i in ids) or NOT_ALLOWED.search(rest):
                return []
            cited += ids
        return list(dict.fromkeys(cited))
