"""Registration, sign-in and sign-out (US-01, US-02, NFR-03)."""
import hashlib
import secrets

from backend.config import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH, SESSION_LIFETIME, TOKEN_BYTES
from backend.errors import AuthenticationError, DuplicateRecordError, ValidationError
from backend.validation import require_email, require_text, to_iso


def hash_token(token):
    """Return the stored form of a sign-in token."""
    return hashlib.sha256(token.encode()).hexdigest()


class AuthService:
    """Account rules. Depends on repositories and a password hasher passed in, not created here."""

    def __init__(self, users, logins, hasher, clock):
        self.users = users
        self.logins = logins
        self.hasher = hasher
        self.clock = clock

    def register(self, name, email, password):
        """Create an account (US-01). An email can only be used once."""
        name = require_text(name, "Name")
        email = require_email(email)
        password = str(password or "")
        if not PASSWORD_MIN_LENGTH <= len(password) <= PASSWORD_MAX_LENGTH:
            raise ValidationError(
                f"Password must be between {PASSWORD_MIN_LENGTH} and {PASSWORD_MAX_LENGTH} characters."
            )
        if self.users.find_by_email(email):
            raise DuplicateRecordError("An account with that email already exists.")
        salt = self.hasher.new_salt()
        self.users.create(name, email, salt, self.hasher.hash(password, salt))

    def sign_in(self, email, password):
        """Check the details and return (token, student name). Raises AuthenticationError if wrong."""
        account = self.users.find_by_email(str(email or "").strip().lower())
        if not account or not self.hasher.verify(str(password or ""), account["salt"], account["password_hash"]):
            raise AuthenticationError("Invalid email or password.")
        now = self.clock()
        self.logins.delete_expired(to_iso(now))
        token = secrets.token_urlsafe(TOKEN_BYTES)
        self.logins.save(hash_token(token), account["id"], to_iso(now + SESSION_LIFETIME))
        return token, account["name"]

    def current_student(self, token):
        """Return the signed-in student for a token, or None."""
        if not token:
            return None
        return self.logins.find_student(hash_token(token), to_iso(self.clock()))

    def sign_out(self, token):
        """End the sign-in session for this token."""
        if token:
            self.logins.delete(hash_token(token))
