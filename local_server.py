"""Run the API locally on port 8001 with local accounts instead of Cognito. Development only."""
import json, sqlite3, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

ROOT = Path(__file__).parent
sys.path[:0] = [str(ROOT / "backend"), str(ROOT)]
from database.store import Store
from functions import api, me
from local.devauth import AuthError, DevAuth
from local.devstore import LocalTable

ORIGIN = "http://localhost:8000"
conn, lock = sqlite3.connect(ROOT / "local_data.db", check_same_thread=False), threading.RLock()
auth = DevAuth(conn, lock)
store = Store(LocalTable(conn, "saved", "routeId", lock), LocalTable(conn, "history", "historyId", lock),
              key_eq=lambda user: user)


class Local(BaseHTTPRequestHandler):
    def send(self, status, body=""):
        self.send_response(status)
        for k, v in (("Access-Control-Allow-Origin", ORIGIN), ("Access-Control-Allow-Headers", "content-type, authorization"),
                     ("Access-Control-Allow-Methods", "GET, POST, DELETE"), ("Content-Type", "application/json")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body.encode())

    def respond(self, res):
        self.send(res["statusCode"], res["body"])

    def dispatch(self, method):
        url = urlsplit(self.path)
        body = self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 25000)).decode()
        if method == "POST" and url.path in ("/routes/search", "/routes/analyze"):
            return self.respond(api.handler({"rawPath": url.path, "body": body}))
        if method == "POST" and url.path in ("/auth/register", "/auth/login"):
            try:
                data = json.loads(body)
                if url.path == "/auth/register":
                    auth.register(data.get("email"), data.get("password"))
                    return self.send(201, json.dumps({"ok": True}))
                return self.send(200, json.dumps({"token": auth.login(data.get("email"), data.get("password"))}))
            except AuthError as e:
                return self.send(e.status, json.dumps({"error": str(e)}))
            except (ValueError, AttributeError):
                return self.send(400, json.dumps({"error": "Invalid request."}))
        key, params = f"{method} {url.path}", None
        if method == "DELETE" and url.path.startswith("/routes/"):
            key, params = "DELETE /routes/{routeId}", {"routeId": url.path.rsplit("/", 1)[1]}
        sub = auth.verify(self.headers.get("Authorization", "").removeprefix("Bearer "))
        event = {"routeKey": key, "body": body, "pathParameters": params,
                 "queryStringParameters": dict(parse_qsl(url.query)),
                 "requestContext": {"authorizer": {"jwt": {"claims": {"sub": sub} if sub else {}}}}}
        self.respond(me.handler(event, db=store))

    do_GET = lambda self: self.dispatch("GET")
    do_POST = lambda self: self.dispatch("POST")
    do_DELETE = lambda self: self.dispatch("DELETE")
    do_OPTIONS = lambda self: self.send(204)


print("FogWatch local API on http://127.0.0.1:8001")
ThreadingHTTPServer(("127.0.0.1", 8001), Local).serve_forever()
