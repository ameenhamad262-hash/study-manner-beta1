"""Password hashing (NFR-03).

Kept apart from AuthService so the hashing method can change (for example to a
stronger algorithm) without touching the sign-in rules.
"""
import hashlib
import hmac
import secrets

from backend.config import PASSWORD_HASH_ITERATIONS, SALT_BYTES


class PasswordHasher:
    """Salted PBKDF2-SHA256 hashing. Two accounts with the same password get different hashes."""

    def new_salt(self):
        """Return a fresh random salt as hex."""
        return secrets.token_hex(SALT_BYTES)

    def hash(self, password, salt):
        """Return the hex hash of the password with this salt."""
        return hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt), PASSWORD_HASH_ITERATIONS
        ).hex()

    def verify(self, password, salt, expected_hash):
        """Return True if the password matches. Uses a constant-time comparison."""
        return hmac.compare_digest(self.hash(password, salt), expected_hash)
