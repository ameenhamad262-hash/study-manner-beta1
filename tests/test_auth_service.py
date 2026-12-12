"""Unit tests for AuthService and PasswordHasher (US-01, US-02, NFR-03). Owner: Alaa."""
import pytest

from backend.config import PASSWORD_MIN_LENGTH
from backend.errors import AuthenticationError, DuplicateRecordError, ValidationError
from backend.validation import require_email
from tests.conftest import create_student


def test_register_creates_one_account(auth):
    auth.register("Sara", "Sara@Example.com", "password1")
    account = auth.users.find_by_email("sara@example.com")
    assert account["name"] == "Sara"


def test_register_twice_with_same_email_is_rejected_and_keeps_first_account(auth):
    auth.register("Sara", "sara@example.com", "password1")
    with pytest.raises(DuplicateRecordError):
        auth.register("Other", "sara@example.com", "different1")
    assert auth.users.find_by_email("sara@example.com")["name"] == "Sara"


@pytest.mark.parametrize("length, accepted", [
    (PASSWORD_MIN_LENGTH - 1, False),  # below the lower boundary
    (PASSWORD_MIN_LENGTH, True),       # on the lower boundary
    (PASSWORD_MIN_LENGTH + 1, True),   # above the lower boundary
])
def test_password_length_boundary(auth, length, accepted):
    password = "a" * length
    if accepted:
        auth.register("Sara", "sara@example.com", password)
    else:
        with pytest.raises(ValidationError):
            auth.register("Sara", "sara@example.com", password)


def test_same_password_gives_different_stored_hashes_and_no_plain_password(auth):
    """NFR-03."""
    auth.register("A", "a@example.com", "samepass1")
    auth.register("B", "b@example.com", "samepass1")
    first = auth.users.find_by_email("a@example.com")
    second = auth.users.find_by_email("b@example.com")
    assert first["password_hash"] != second["password_hash"]
    assert "samepass1" not in str(first) and "samepass1" not in str(second)


def test_sign_in_with_wrong_password_raises(auth):
    create_student(auth)
    with pytest.raises(AuthenticationError):
        auth.sign_in("sara@example.com", "wrongpass1")


def test_sign_in_token_identifies_student_until_sign_out(auth, clock):
    create_student(auth)
    token, _ = auth.sign_in("sara@example.com", "password1")
    assert auth.current_student(token)["email"] == "sara@example.com"
    auth.sign_out(token)
    assert auth.current_student(token) is None


def test_sign_in_token_expires_after_session_lifetime(auth, clock):
    create_student(auth)
    token, _ = auth.sign_in("sara@example.com", "password1")
    clock.advance(days=7, seconds=1)
    assert auth.current_student(token) is None


# Test on a teammate's module (Ameen's validation.py), added through Alaa's PR.
@pytest.mark.parametrize("email", ["student.uni", "a@b", "@example.com", "two words@example.com"])
def test_require_email_rejects_invalid_addresses(email):
    with pytest.raises(ValidationError):
        require_email(email)
