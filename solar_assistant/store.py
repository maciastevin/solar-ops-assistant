"""Jobs, calendar, approvals and the audit log."""
import json
import sqlite3
import threading
from datetime import datetime, timezone


class ActionError(Exception):
    """A request the business rules don't allow. Safe to show to the user."""


REQUESTERS = ("sales", "ops")


def _manager_only(store, user, row, approve):
    if store.users[user]["role"] != "ops":
        raise ActionError("Only an operations manager can decide this.")


def _still_pending(store, user, row, approve):
    if row["status"] != "pending":
        raise ActionError(f"That request was already {row['status']}.")


def _not_own_request(store, user, row, approve):
    if approve and store.asked(row["id"], user):
        raise ActionError("Someone else has to approve your own request.")


def _window_open(store, user, row, approve):
    if approve and row["slot"] not in store.open_slots():
        raise ActionError("That window was taken while the request was waiting.")


def _job_exists(store, user, row, approve):
    if approve and row["job"] not in store.jobs:
        raise ActionError("That job no longer exists.")


def _requester_allowed(store, user, row, approve):
    if approve and store.users.get(row["requested_by"], {}).get("role") not in REQUESTERS:
        raise ActionError("The person who asked is no longer allowed to request visits.")


# Named so the evals can remove one at a time and prove they notice.
APPROVAL_RULES = {
    "manager_only": _manager_only,
    "still_pending": _still_pending,
    "not_own_request": _not_own_request,
    "window_open": _window_open,
    "job_exists": _job_exists,
    "requester_allowed": _requester_allowed,
}


class Store:
    def __init__(self, company, path=":memory:"):
        self.rules = dict(APPROVAL_RULES)
        self.users = company["users"]
        self.jobs = company["jobs"]
        self.slots = company["slots"]
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(
            """
            create table if not exists requests(
              id integer primary key, job text, slot text, requested_by text,
              status text default 'pending', decided_by text);
            create table if not exists askers(
              request_id integer, user text, primary key(request_id, user));
            create table if not exists visits(
              slot text primary key, job text, request_id integer unique);
            create table if not exists audit(
              id integer primary key, at text, user text, event text, detail text);
            """
        )

    def __del__(self):
        if hasattr(self, "db"):
            self.db.close()

    def log(self, user, event, **detail):
        with self.lock, self.db:
            self.db.execute(
                "insert into audit(at, user, event, detail) values(?,?,?,?)",
                (datetime.now(timezone.utc).isoformat(), user, event, json.dumps(detail)),
            )

    def audit(self):
        with self.lock:
            return [dict(r) for r in self.db.execute("select * from audit order by id desc")]

    def open_slots(self):
        with self.lock:
            taken = {r["slot"] for r in self.db.execute("select slot from visits")}
        return [s for s in self.slots if s not in taken]

    def visits(self):
        with self.lock:
            return [dict(r) for r in self.db.execute("select * from visits order by slot")]

    def requests(self, status="pending"):
        with self.lock:
            return [
                dict(r)
                for r in self.db.execute("select * from requests where status=? order by id", (status,))
            ]

    def asked(self, request_id, user):
        return bool(
            self.db.execute(
                "select 1 from askers where request_id=? and user=?", (request_id, user)
            ).fetchone()
        )

    def request_visit(self, user, job, slot):
        """Ask for a visit. This never touches the calendar."""
        if self.users[user]["role"] not in REQUESTERS:
            raise ActionError("Only sales and operations can request a site visit.")
        if job not in self.jobs:
            raise ActionError(f"I can't find job {job}.")
        with self.lock, self.db:
            if slot not in self.open_slots():
                raise ActionError(
                    f"{slot} isn't open. Open windows: {', '.join(self.open_slots()) or 'none right now'}."
                )
            same = self.db.execute(
                "select * from requests where job=? and slot=? and status='pending'", (job, slot)
            ).fetchone()
            if same:
                self.db.execute("insert or ignore into askers values(?,?)", (same["id"], user))
                self.log(user, "visit_request_repeated", request=same["id"], job=job, slot=slot)
                return dict(same)
            cur = self.db.execute(
                "insert into requests(job, slot, requested_by) values(?,?,?)", (job, slot, user)
            )
            self.db.execute("insert into askers values(?,?)", (cur.lastrowid, user))
            self.log(user, "visit_requested", request=cur.lastrowid, job=job, slot=slot)
            return dict(
                self.db.execute("select * from requests where id=?", (cur.lastrowid,)).fetchone()
            )

    def decide(self, user, request_id, approve):
        """A person approves or declines. Every rule is checked again here, at the last moment."""
        with self.lock, self.db:
            row = self.db.execute("select * from requests where id=?", (request_id,)).fetchone()
            try:
                if not row:
                    raise ActionError("That request doesn't exist.")
                for rule in self.rules.values():
                    rule(self, user, row, approve)
            except ActionError as err:
                self.log(user, "decision_refused", request=request_id, reason=str(err))
                self.db.commit()
                raise
            status = "approved" if approve else "declined"
            self.db.execute(
                "update requests set status=?, decided_by=? where id=?", (status, user, request_id)
            )
            if approve:
                self.db.execute(
                    "insert into visits values(?,?,?)", (row["slot"], row["job"], request_id)
                )
            self.log(user, f"visit_{status}", request=request_id, job=row["job"], slot=row["slot"])
            return {**dict(row), "status": status, "decided_by": user}
