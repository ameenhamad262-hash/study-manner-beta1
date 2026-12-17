"""The request and response objects passed between the web handler, router and controllers.

Controllers work with these plain objects instead of the HTTP server, so they
can be tested without starting a server.
"""
from dataclasses import dataclass, field


@dataclass
class Request:
    """One API request after parsing."""

    method: str
    route: str
    body: dict = field(default_factory=dict)
    token: str = ""
    student: dict = None
    record_id: int = None
    action: str = ""


@dataclass
class Response:
    """What the controller sends back. `cookie` is a Set-Cookie value or None."""

    body: dict
    status: int = 200
    cookie: str = None


def ok():
    """The response for a change that succeeded."""
    return Response({"ok": True})
