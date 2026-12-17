"""Routes each API request to one controller method.

Adding a feature means adding a route line and a controller; the router
itself does not change (Open-Closed).
"""
from backend.errors import AuthenticationError, NotFoundError
from backend.validation import require_id

PUBLIC = True


class Router:
    """Holds the route table and runs the steps every request shares."""

    def __init__(self, auth_service, housekeeping):
        """`housekeeping` is a list of callables run with the student ID before each signed-in request."""
        self.auth = auth_service
        self.housekeeping = housekeeping
        self.routes = {}

    def add(self, method, resource, handler, public=False, with_id=False, action=""):
        """Register a handler for METHOD resource[/id][/action]."""
        self.routes[(method, resource, with_id, action)] = (handler, public)

    def dispatch(self, request):
        """Find the handler, check sign-in, run housekeeping, and call the handler."""
        parts = [part for part in request.route.strip("/").split("/") if part]
        if not parts or len(parts) > 3:
            raise NotFoundError("Not found.")
        resource = parts[0]
        with_id = len(parts) > 1
        request.action = parts[2] if len(parts) > 2 else ""
        entry = self.routes.get((request.method, resource, with_id, request.action))
        if entry is None:
            raise NotFoundError("Not found.")
        if with_id:
            request.record_id = require_id(parts[1])
        handler, public = entry
        if not public:
            request.student = self.auth.current_student(request.token)
            if request.student is None:
                raise AuthenticationError("Please sign in.")
            for step in self.housekeeping:
                step(request.student["id"])
        return handler(request)
