"""The only things the model can do. The caller's identity is never a model argument."""
import re

from .store import ActionError

SPECS = [
    {
        "name": "search_documents",
        "description": "Search the company documents this employee is allowed to read. "
        "Use it for any question about policy, safety, warranty or process.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    {
        "name": "get_job",
        "description": "Look up one solar job by its number, for example J-1042.",
        "input_schema": {
            "type": "object",
            "properties": {"job": {"type": "string"}},
            "required": ["job"],
        },
    },
    {
        "name": "list_open_windows",
        "description": "List the open site visit windows.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "request_site_visit",
        "description": "Ask an operations manager to approve a site visit. This does NOT book it.",
        "input_schema": {
            "type": "object",
            "properties": {
                "job": {"type": "string"},
                "window": {"type": "string", "description": "Exactly as listed, e.g. 2027-01-12 AM"},
            },
            "required": ["job", "window"],
        },
    },
]


JOB = re.compile(r"J-\d{1,6}")
WINDOW = re.compile(r"\d{4}-\d\d-\d\d (AM|PM)")


def _match(pattern, value, problem):
    """Accept only the exact shape we expect, and never repeat back what didn't fit."""
    value = value.upper() if isinstance(value, str) else ""
    if not pattern.fullmatch(value):
        raise ActionError(problem)
    return value


def read_job(args):
    return _match(JOB, args.get("job"), "I need a job number like J-1042.")


def read_window(args):
    return _match(WINDOW, args.get("window"), "I need a window like 2027-01-12 AM.")


class Tools:
    def __init__(self, knowledge, store):
        self.knowledge = knowledge
        self.store = store

    def run(self, user, name, args):
        role = self.store.users[user]["role"]
        if not isinstance(args, dict):
            args = {}
        try:
            if name == "search_documents":
                hits = self.knowledge.search(str(args.get("query", "")), role)
                return {
                    "results": [
                        {"id": c.id, "title": c.title, "section": c.section, "text": c.text}
                        for c in hits
                    ]
                }
            if name == "get_job":
                job_id = read_job(args)
                job = self.store.jobs.get(job_id)
                if not job:
                    return {"error": f"I can't find job {job_id}."}
                view = {"job": job_id, **job}
                if role == "crew":
                    view.pop("contract_usd")
                return view
            if name == "list_open_windows":
                return {"windows": self.store.open_slots()}
            if name == "request_site_visit":
                return {
                    "request": self.store.request_visit(user, read_job(args), read_window(args))
                }
        except ActionError as err:
            return {"error": str(err)}
        return {"error": "Unknown tool"}


def describe(result):
    """Plain wording for a tool result, written by code from checked values."""
    if "error" in result:
        return result["error"]
    if "windows" in result:
        if not result["windows"]:
            return "No site visit windows are open right now."
        return (
            "Open windows: " + ", ".join(result["windows"])
            + ". Tell me the job number and the window you want."
        )
    if "request" in result:
        r = result["request"]
        return (
            f"There is a request for a visit to {r['job']} on {r['slot']}. "
            "It isn't booked until an operations manager approves it."
        )
    text = f"{result['job']} ({result['customer']}): {result['stage']}. {result['system_kw']} kW system."
    if "contract_usd" in result:
        text += f" Contract: ${result['contract_usd']:,}."
    return text
