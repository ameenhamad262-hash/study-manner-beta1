"""Data access for student accounts (table: users)."""
from backend.database import INTEGRITY_ERRORS
from backend.errors import DuplicateRecordError


class UserRepository:
    """Saves and finds student accounts."""

    def __init__(self, db):
        self.db = db

    def create(self, name, email, salt, password_hash):
        """Save a new account. Raises DuplicateRecordError if the email is taken."""
        try:
            self.db.execute(
                "INSERT INTO users(name, email, salt, password_hash) VALUES(?, ?, ?, ?)",
                (name, email, salt, password_hash),
            )
        except INTEGRITY_ERRORS:
            raise DuplicateRecordError("An account with that email already exists.") from None

    def find_by_email(self, email):
        """Return the account with this email, including its salt and hash, or None."""
        return self.db.fetch_one("SELECT * FROM users WHERE email = ?", (email,))
