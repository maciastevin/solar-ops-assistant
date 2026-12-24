"""Small local web app. Demo sign-in only: see the README before using this for real."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .assistant import MODEL_ERRORS, Assistant
from .store import ActionError

PAGE = Path(__file__).parent / "index.html"


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        def send(self, status, body, kind="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(status)
            self.send_header("content-type", kind)
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def user(self):
            user = self.headers.get("x-demo-user", "")
            return user if user in app.store.users else None

        def state(self, user):
            role = app.store.users[user]["role"]
            return {
                "pending": [
                    r for r in app.store.requests() if role == "ops" or r["requested_by"] == user
                ],
                "visits": app.store.visits(),
                "audit": app.store.audit()[:20] if role == "ops" else [],
            }

        def do_GET(self):
            if self.path == "/":
                return self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            if self.path == "/api/users":
                return self.send(200, {"users": app.store.users, "model": app.model.name})
            user = self.user()
            if not user:
                return self.send(401, {"error": "Pick a demo user first."})
            if self.path == "/api/state":
                return self.send(200, self.state(user))
            return self.send(404, {"error": "Not found"})

        def do_POST(self):
            user = self.user()
            if not user:
                return self.send(401, {"error": "Pick a demo user first."})
            try:
                size = int(self.headers.get("content-length", 0))
                if size < 0:
                    return self.send(400, {"error": "Bad request"})
                if size > 10_000:
                    return self.send(413, {"error": "That message is too long."})
                body = json.loads(self.rfile.read(size))
                if self.path == "/api/ask":
                    text = body["text"].strip()
                    if not text:
                        return self.send(400, {"error": "Type a question first."})
                    try:
                        return self.send(200, app.ask(user, text))
                    except MODEL_ERRORS:
                        return self.send(502, {"error": "The AI model couldn't be reached. Try again."})
                if self.path == "/api/decide":
                    if type(body["id"]) is not int or type(body["approve"]) is not bool:
                        return self.send(400, {"error": "Bad request"})
                    return self.send(200, app.store.decide(user, body["id"], body["approve"]))
            except ActionError as err:
                return self.send(403, {"error": str(err)})
            except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
                return self.send(400, {"error": "Bad request"})
            return self.send(404, {"error": "Not found"})

        def log_message(self, *args):
            pass

    return Handler


def main():
    app = Assistant(db=os.environ.get("SOLAR_DB", ":memory:"))
    port = int(os.environ.get("PORT", "8000"))
    print(f"Solar Ops Assistant ({app.model.name}): http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), make_handler(app)).serve_forever()
