"""Single-operator loopback UI. No direct simulation launch or external model access."""
from argparse import ArgumentParser
from datetime import date
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path

from assistant.session import Session, LANE


def local_translation(port):
    """Optional local chat-completions adapter. Send only grammar and user text."""
    def translate(text, grammar):
        conn = HTTPConnection("127.0.0.1", port, timeout=5)
        try:
            prompt = ("Return only a JSON object with intent and value, both strings. "
                      "Use an empty value for no parameter. If unclear use unknown. "
                      "Only translate a single supported request. Grammar " + json.dumps(grammar))
            body = json.dumps(dict(model="local", temperature=0, max_tokens=120, messages=[
                dict(role="system", content=prompt), dict(role="user", content=text)]))
            conn.request("POST", "/v1/chat/completions", body, {"Content-Type": "application/json"})
            response = conn.getresponse()
            if response.status != 200:
                raise RuntimeError("model unavailable")
            result = json.loads(response.read(16384))
            return json.loads(result["choices"][0]["message"]["content"])
        except (HTTPException, TypeError, KeyError, IndexError, ValueError, RecursionError):
            raise RuntimeError("invalid model response") from None
        finally:
            conn.close()
    return translate


class Handler(BaseHTTPRequestHandler):
    def send_body(self, body, code=200, mime="application/json"):
        self.send_response(code)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def valid_host(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        files = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
                 "/style.css": ("style.css", "text/css")}
        if not self.valid_host():
            return self.send_error(403)
        if self.path == "/state":
            session = self.server.session
            stack, _ = session.current()
            return self.send_body(json.dumps(dict(state=stack[-1] if stack else {},
                                                  day=session.day.isoformat(), lane=LANE,
                                                  history=session.history())).encode())
        if self.path not in files:
            return self.send_error(404)
        name, mime = files[self.path]
        self.send_body(Path(__file__).with_name(name).read_bytes(), mime=mime)

    def do_POST(self):
        if (not self.valid_host() or self.path != "/ask" or
                self.headers.get("Origin") != "http://"+self.headers["Host"] or
                self.headers.get("Content-Type") != "application/json"):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 4096:
                raise ValueError
            body = json.loads(self.rfile.read(size))
            result = self.server.session.request(**body)
        except (ValueError, TypeError, RecursionError):
            return self.send_body(b'{"message":"Invalid or conflicting request"}', 400)
        self.send_body(json.dumps(result).encode())


if __name__ == "__main__":
    cli = ArgumentParser()
    cli.add_argument("journal", type=Path)
    cli.add_argument("--port", type=int, default=8727)
    cli.add_argument("--day", type=date.fromisoformat, default=date(2026, 6, 21))
    cli.add_argument("--model-port", type=int, choices=None)
    args = cli.parse_args()
    if args.model_port is not None and (not 1 <= args.model_port <= 65535 or args.model_port == args.port):
        cli.error("choose a separate valid local inference port")
    adapter = local_translation(args.model_port) if args.model_port else None
    with HTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.session = Session(args.journal, args.day, adapter)
        print(f"http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        finally:
            server.session.db.close()
