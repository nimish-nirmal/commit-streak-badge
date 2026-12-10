"""HTTP server + WSGI app (stdlib only).

Routes:
  /api, /api/, /api/streak  -> dynamic SVG/JSON API (see handler.py)
  /                          -> redirect to /demo/
  everything else            -> static files from the repository root
                                (traversal-guarded), so one command serves
                                both the demo site and the API locally.

Environment:
  GITHUB_TOKEN (or TOKEN / STREAK_TOKEN)  token for GraphQL (server-side only)
  STREAK_FIXTURE_FILE                     path to a JSON fixture
                                          {"days": [["2024-01-01", 3], ...]}
                                          served instead of live GitHub data
  STREAK_DEMO=1                           serve deterministic demo data
  PORT                                    listen port (default 8000)
"""
import argparse
import json
import mimetypes
import os
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from .handler import handle_request
from .streak import demo_days

REPO_ROOT = Path(__file__).resolve().parents[3]
API_PATHS = {"/api", "/api/", "/api/streak", "/api/streak/"}
_REASONS = {200: "OK", 400: "Bad Request", 404: "Not Found", 405: "Method Not Allowed", 429: "Too Many Requests", 500: "Internal Server Error", 501: "Not Implemented", 502: "Bad Gateway"}


def _fixture_days():
    fixture = os.environ.get("STREAK_FIXTURE_FILE")
    if fixture:
        data = json.loads(Path(fixture).read_text(encoding="utf-8"))
        return [(d, int(c)) for d, c in data["days"]]
    if os.environ.get("STREAK_DEMO") == "1":
        return demo_days(date.today())
    return None


def _params(query: str) -> dict:
    parsed = parse_qs(query, keep_blank_values=True)
    return {k: v[0] for k, v in parsed.items()}


def handle_api(params: dict):
    return handle_request(params, fixture_days=_fixture_days())


def _serve_static(rel_path: str):
    """Return (status, content_type, body_bytes)."""
    rel = unquote(rel_path).lstrip("/")
    if rel in ("", "/"):
        return 302, "text/html; charset=utf-8", b""
    target = (REPO_ROOT / rel).resolve()
    try:
        target.relative_to(REPO_ROOT)
    except ValueError:
        return 404, "text/plain; charset=utf-8", b"Not Found"
    if target.is_dir():
        index = target / "index.html"
        if index.is_file():
            target = index
        else:
            return 404, "text/plain; charset=utf-8", b"Not Found"
    if not target.is_file():
        return 404, "text/plain; charset=utf-8", b"Not Found"
    ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
    if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
        ctype += "; charset=utf-8"
    return 200, ctype, target.read_bytes()


class _Handler(BaseHTTPRequestHandler):
    server_version = "CommitStreakBadge/1.0"

    def log_message(self, fmt, *args):  # keep test/server logs quiet
        pass

    def _send(self, status, headers: dict, body):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status, _REASONS.get(status, ""))
        for key, value in headers.items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_OPTIONS(self):
        self._cors_preflight()

    def _cors_preflight(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _route(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path in API_PATHS:
            if self.command not in ("GET", "HEAD"):
                self._send(405, {"Allow": "GET, OPTIONS", "Content-Type": "text/plain; charset=utf-8"}, "Method Not Allowed")
                return
            status, headers, body = handle_api(_params(parsed.query))
            self._send(status, headers, body)
            return
        if path == "/":
            self.send_response(302)
            self.send_header("Location", "/demo/")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        status, ctype, body = _serve_static(path)
        self._send(status, {"Content-Type": ctype}, body)

    do_GET = _route
    do_HEAD = _route

    def do_POST(self):
        self._route()


def make_server(host="127.0.0.1", port=8000):
    return ThreadingHTTPServer((host, port), _Handler)


def application(environ, start_response):
    """Minimal WSGI adapter (works behind gunicorn/any WSGI host)."""
    path = environ.get("PATH_INFO", "/")
    method = environ.get("REQUEST_METHOD", "GET")
    if method == "OPTIONS":
        start_response("204 No Content", [
            ("Access-Control-Allow-Origin", "*"),
            ("Access-Control-Allow-Methods", "GET, OPTIONS"),
            ("Access-Control-Allow-Headers", "Content-Type"),
            ("Content-Length", "0"),
        ])
        return [b""]
    if path in API_PATHS:
        if method not in ("GET", "HEAD"):
            start_response("405 Method Not Allowed", [("Allow", "GET, OPTIONS"), ("Content-Type", "text/plain")])
            return [b"Method Not Allowed"]
        status, headers, body = handle_api(_params(environ.get("QUERY_STRING", "")))
        start_response(f"{status} {_REASONS.get(status, '')}", list(headers.items()))
        return [body.encode("utf-8")]
    if path == "/":
        start_response("302 Found", [("Location", "/demo/"), ("Content-Length", "0")])
        return [b""]
    status, ctype, body = _serve_static(path)
    start_response(f"{status} {_REASONS.get(status, '')}", [("Content-Type", ctype), ("Content-Length", str(len(body)))])
    return [body]


app = application


def main(argv=None):
    ap = argparse.ArgumentParser(description="commit-streak-badge server")
    ap.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    args = ap.parse_args(argv)
    server = make_server(args.host, args.port)
    print(f"Serving demo at http://{args.host}:{args.port}/demo/  API at /api?user=<name>")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
