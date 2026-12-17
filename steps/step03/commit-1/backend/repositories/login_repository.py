"""Data access for sign-in sessions (table: logins).

Only a hash of each sign-in token is stored, so a copy of the database
cannot be used to sign in as a student.
"""


class LoginRepository:
    """Saves, finds and removes sign-in tokens."""

    def __init__(self, db):
        self.db = db

    def save(self, token_hash, student_id, expires_iso):
        """Store a new sign-in token for a student."""
        self.db.execute(
            "INSERT INTO logins(token_hash, user_id, expires) VALUES(?, ?, ?)",
            (token_hash, student_id, expires_iso),
        )

    def find_student(self, token_hash, now_iso):
        """Return the student signed in with this token, or None if it is unknown or expired."""
        return self.db.fetch_one(
            "SELECT u.id, u.name, u.email FROM logins l JOIN users u ON u.id = l.user_id "
            "WHERE l.token_hash = ? AND l.expires > ?",
            (token_hash, now_iso),
        )

    def delete(self, token_hash):
        """Sign out one token."""
        self.db.execute("DELETE FROM logins WHERE token_hash = ?", (token_hash,))

    def delete_expired(self, now_iso):
        """Remove tokens that can no longer be used."""
        self.db.execute("DELETE FROM logins WHERE expires <= ?", (now_iso,))
