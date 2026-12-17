"""Request handling for registration, sign-in and sign-out (UC-01, UC-02)."""
from backend.config import SECURE_COOKIES, SESSION_COOKIE_NAME, SESSION_LIFETIME
from backend.http import Response, ok


def session_cookie(token, max_age_seconds):
    """Build the Set-Cookie value. HttpOnly keeps the token away from page scripts."""
    cookie = f"{SESSION_COOKIE_NAME}={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={max_age_seconds}"
    return cookie + "; Secure" if SECURE_COOKIES else cookie


class AuthController:
    """Passes account requests to AuthService and shapes the responses."""

    def __init__(self, auth_service):
        self.auth = auth_service

    def register(self, request):
        self.auth.register(request.body.get("name"), request.body.get("email"), request.body.get("password"))
        return Response({"message": "Account created. Please sign in."}, status=201)

    def login(self, request):
        token, name = self.auth.sign_in(request.body.get("email"), request.body.get("password"))
        return Response({"name": name}, cookie=session_cookie(token, int(SESSION_LIFETIME.total_seconds())))

    def logout(self, request):
        self.auth.sign_out(request.token)
        response = ok()
        response.cookie = session_cookie("", 0)
        return response
