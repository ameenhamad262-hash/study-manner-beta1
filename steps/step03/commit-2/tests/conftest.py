"""Shared pytest fixtures.

Each test gets a fresh SQLite database and a clock it controls. The service
fixtures wire only the classes a test asks for, so a unit test of TaskService
does not depend on the rest of the system. Imports sit inside the fixtures so
each fixture only needs its own module.
"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.database import SQLiteDatabase  # noqa: E402

# Part A's worked example: an exam on Friday at 10 am, entered on Monday.
MONDAY_9AM = datetime(2026, 12, 7, 9, 0, tzinfo=timezone.utc)
FRIDAY_10AM = datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc)
TEST_PASSWORD = "password1"


class FixedClock:
    """A clock that only moves when the test moves it."""

    def __init__(self, start=MONDAY_9AM):
        self.now = start

    def __call__(self):
        return self.now

    def set(self, moment):
        self.now = moment

    def advance(self, **kwargs):
        self.now += timedelta(**kwargs)


@pytest.fixture
def clock():
    return FixedClock()


@pytest.fixture
def db(tmp_path):
    database = SQLiteDatabase(tmp_path / "test.db")
    database.create_schema()
    yield database
    database.connection.close()


# --- Accounts (Alaa) ---------------------------------------------------------

@pytest.fixture
def auth(db, clock):
    from backend.repositories.login_repository import LoginRepository
    from backend.repositories.user_repository import UserRepository
    from backend.services.auth_service import AuthService
    from backend.services.password_hasher import PasswordHasher
    return AuthService(UserRepository(db), LoginRepository(db), PasswordHasher(), clock)


def create_student(auth, email="sara@example.com", name="Sara"):
    """Register a student and return their account row."""
    auth.register(name, email, TEST_PASSWORD)
    return auth.users.find_by_email(email)


@pytest.fixture
def student(auth):
    return create_student(auth)
