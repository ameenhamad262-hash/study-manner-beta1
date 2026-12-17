"""The HTTP layer: turns raw HTTP into Request objects and Response objects back into HTTP.

Used by Vercel (api/index.py exposes the handler class) and by the local demo
server. It also serves the files in public/ when running locally.
"""
import json
from http import cookies
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

from backend.app import build_router
from backend.config import DATABASE_URL, MAX_REQUEST_BYTES, PUBLIC_DIR, RUNNING_ON_VERCEL, SESSION_COOKIE_NAME
from backend.database import connect
from backend.errors import AppError, ForbiddenError, ValidationError
from backend.http import Request, Response

API_ENTRY = "/api/index"
CONTENT_TYPES = {"html": "text/html", "js": "text/javascript", "css": "text/css", "svg": "image/svg+xml"}


def route_from_path(path, query):
    """Return the API route: /api/index?route=tasks/3 and /api/tasks/3 both give 'tasks/3'."""
    if path == API_ENTRY:
        return parse_qs(query).get("route", [""])[0].strip("/")
    return path.removeprefix("/api/").strip("/")


def token_from_cookie(header):
    """Return the sign-in token from the Cookie header, or an empty string."""
    jar = cookies.SimpleCookie()
    try:
        jar.load(header or "")
        return jar[SESSION_COOKIE_NAME].value
    except (KeyError, cookies.CookieError):
        return ""


def handle(request, connect_database=connect, router_factory=build_router):
    """Run one API request in one database transaction and return the Response."""
    try:
        with connect_database() as db:
            return router_factory(db).dispatch(request)
    except AppError as error:
        return Response({"error": str(error)}, status=error.status)


class StudyMannerHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the API (and the static files when running locally)."""

    def log_message(self, *args):
        """Silence the default per-request console log."""

    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    def do_PUT(self):
        self._handle("PUT")

    def do_DELETE(self):
        self._handle("DELETE")

    def _handle(self, method):
        url = urlparse(self.path)
        if method == "GET" and not url.path.startswith("/api"):
            self._send_static(url.path)
            return
        if RUNNING_ON_VERCEL and not DATABASE_URL:
            self._send(Response({"error": "Database not configured. Add DATABASE_URL in Vercel."}, status=503))
            return
        try:
            self._check_origin(method)
            request = Request(method, route_from_path(url.path, url.query), self._read_body(method),
                              token_from_cookie(self.headers.get("Cookie")))
            self._send(handle(request))
        except AppError as error:
            self._send(Response({"error": str(error)}, status=error.status))
        except Exception as error:  # Any other failure: log the type only, never request data.
            print("API error:", type(error).__name__, flush=True)
            self._send(Response({"error": "The service could not complete this request. Please try again."},
                                status=500))

    def _check_origin(self, method):
        """Reject changes sent from another website (cross-site request forgery)."""
        origin = self.headers.get("Origin")
        if method != "GET" and origin and urlparse(origin).netloc != self.headers.get("Host"):
            raise ForbiddenError("Invalid request origin.")

    def _read_body(self, method):
        if method not in ("POST", "PUT"):
            return {}
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            raise ValidationError("Invalid request.") from None
        if size < 0 or size > MAX_REQUEST_BYTES:
            raise ValidationError("Request is too large.")
        try:
            data = json.loads(self.rfile.read(size) or b"{}")
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ValidationError("Invalid request.") from None
        if not isinstance(data, dict):
            raise ValidationError("Invalid request.")
        return data

    def _send(self, response):
        body = json.dumps(response.body).encode()
        self.send_response(response.status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if response.cookie:
            self.send_header("Set-Cookie", response.cookie)
        self.end_headers()
        self.wfile.write(body)

    def _send_static(self, path):
        """Serve a file from public/ for the local demo. Vercel serves these itself."""
        name = "index.html" if path in ("", "/") else path.lstrip("/")
        file = (PUBLIC_DIR / name).resolve()
        extension = file.suffix.lstrip(".")
        if PUBLIC_DIR.resolve() not in file.parents or not file.is_file() or extension not in CONTENT_TYPES:
            self._send(Response({"error": "Not found."}, status=404))
            return
        body = file.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", CONTENT_TYPES[extension] + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
