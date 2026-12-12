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


# --- Subjects and tasks (Ahmed) ----------------------------------------------

@pytest.fixture
def subjects(db):
    from backend.repositories.subject_repository import SubjectRepository
    from backend.services.subject_service import SubjectService
    return SubjectService(SubjectRepository(db))


def create_subject(subjects, student_id, name="Mathematics"):
    """Add a subject and return its ID."""
    subjects.add_subject(student_id, name)
    return next(s["id"] for s in subjects.get_subjects(student_id) if s["name"] == name)


@pytest.fixture
def subject_id(subjects, student):
    return create_subject(subjects, student["id"])


@pytest.fixture
def tasks(db, clock):
    from backend.repositories.subject_repository import SubjectRepository
    from backend.repositories.task_repository import TaskRepository
    from backend.services.task_service import TaskService
    return TaskService(TaskRepository(db), SubjectRepository(db), clock)


def create_task(tasks, student_id, subject_id, deadline=FRIDAY_10AM, reminder=True, title="Maths exam"):
    """Add an exam task and return its row."""
    tasks.validate_and_create_task(student_id, {
        "title": title, "subject_id": subject_id, "kind": "Exam", "priority": "High",
        "deadline": deadline.isoformat(), "reminder_enabled": reminder,
    })
    return [task for task in tasks.get_tasks(student_id) if task["title"] == title][-1]


# --- Study sessions and reminders (Ameen) ------------------------------------

@pytest.fixture
def schedule(db):
    from backend.repositories.session_repository import SessionRepository
    from backend.repositories.subject_repository import SubjectRepository
    from backend.repositories.task_repository import TaskRepository
    from backend.services.schedule_service import ScheduleService
    return ScheduleService(SessionRepository(db), SubjectRepository(db), TaskRepository(db))


@pytest.fixture
def reminders(db, clock, tasks):
    """ReminderService, subscribed to the tasks fixture like the real composition root does."""
    from backend.repositories.reminder_repository import ReminderRepository
    from backend.repositories.task_repository import TaskRepository
    from backend.services.reminder_service import ReminderService
    service = ReminderService(TaskRepository(db), ReminderRepository(db), clock)
    tasks.subscribe(service)
    return service


# --- Progress (Rawaz) --------------------------------------------------------

@pytest.fixture
def progress(db):
    from backend.repositories.session_repository import SessionRepository
    from backend.repositories.task_repository import TaskRepository
    from backend.services.progress_service import ProgressService
    return ProgressService(TaskRepository(db), SessionRepository(db))


# --- Whole server stack through the router (system tests) --------------------

class ApiClient:
    """Calls the API through the real router, keeping the sign-in token like a browser keeps its cookie."""

    def __init__(self, db, clock):
        self.db = db
        self.clock = clock
        self.token = ""

    def call(self, method, route, body=None):
        from backend.app import build_router
        from backend.errors import AppError
        from backend.http import Request
        request = Request(method, route, body or {}, self.token)
        try:
            response = build_router(self.db, self.clock).dispatch(request)
        except AppError as error:
            return error.status, {"error": str(error)}
        if response.cookie and response.cookie.startswith("session="):
            self.token = response.cookie.split(";")[0].split("=", 1)[1]
        return response.status, response.body

    def sign_up_and_in(self, email="sara@example.com", password=TEST_PASSWORD):
        self.call("POST", "register", {"name": "Sara", "email": email, "password": password})
        return self.call("POST", "login", {"email": email, "password": password})


@pytest.fixture
def api(db, clock):
    return ApiClient(db, clock)
