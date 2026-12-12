"""System-level tests through the API router, traced to user stories and NFRs. Owner: Rawaz.

These run the whole server stack (router, controllers, services, repositories,
SQLite) without a browser. The BB-xx IDs match the black-box test cases in
docs/test-cases.md.
"""
import time
from datetime import timedelta

import pytest

from tests.conftest import FRIDAY_10AM

DASHBOARD_LIMIT_SECONDS = 3
LOADS = 10


def add_subject(api, name="Mathematics"):
    api.call("POST", "subjects", {"name": name})
    return next(s["id"] for s in api.call("GET", "state")[1]["subjects"] if s["name"] == name)


def add_task(api, subject_id, title="Maths exam", deadline=FRIDAY_10AM, reminder=True):
    return api.call("POST", "tasks", {"title": title, "subject_id": subject_id, "kind": "Exam",
                                      "priority": "High", "deadline": deadline.isoformat(),
                                      "reminder_enabled": reminder})


def test_bb01_registration_with_unused_email_creates_account(api):
    status, body = api.call("POST", "register", {"name": "Sara", "email": "sara@example.com",
                                                 "password": "password1"})
    assert status == 201


def test_bb02_second_registration_with_same_email_is_rejected(api):
    api.sign_up_and_in()
    status, body = api.call("POST", "register", {"name": "Ali", "email": "sara@example.com",
                                                 "password": "password2"})
    assert status == 400 and "already exists" in body["error"]


def test_bb06_invalid_sign_in_leaves_dashboard_closed(api):
    api.sign_up_and_in()
    api.call("POST", "logout")
    status, _ = api.call("POST", "login", {"email": "sara@example.com", "password": "wrong-password"})
    assert status == 401 and api.call("GET", "state")[0] == 401


def test_bb07_dashboard_shows_exam_and_session_only_to_owner(api, db, clock):
    api.sign_up_and_in()
    subject = add_subject(api)
    add_task(api, subject)
    api.call("POST", "sessions", {"title": "Revision", "subject_id": subject,
                                  "starts_at": (FRIDAY_10AM - timedelta(days=2)).isoformat(),
                                  "planned_minutes": 60})
    state = api.call("GET", "state")[1]
    assert len(state["tasks"]) == 1 and len(state["sessions"]) == 1
    api.call("POST", "logout")
    api.sign_up_and_in(email="ali@example.com")
    other = api.call("GET", "state")[1]
    assert other["tasks"] == [] and other["sessions"] == []


def test_bb10_task_with_empty_title_is_rejected(api):
    api.sign_up_and_in()
    status, body = add_task(api, add_subject(api), title="")
    assert status == 400 and api.call("GET", "state")[1]["tasks"] == []


def test_bb11_task_with_other_students_subject_is_rejected(api):
    api.sign_up_and_in()
    foreign_subject = add_subject(api)
    api.call("POST", "logout")
    api.sign_up_and_in(email="ali@example.com")
    status, _ = add_task(api, foreign_subject)
    assert status == 400


def test_bb17_reminder_is_not_duplicated_when_app_is_reopened(api, clock):
    api.sign_up_and_in()
    add_task(api, add_subject(api))
    clock.set(FRIDAY_10AM - timedelta(hours=2))
    for _ in range(3):
        state = api.call("GET", "state")[1]
    assert len(state["reminders"]) == 1


def test_bb19_progress_counts_two_recorded_sessions_as_65_minutes(api):
    api.sign_up_and_in()
    subject = add_subject(api)
    for minutes in (40, 25, None):
        api.call("POST", "sessions", {"title": "Study", "subject_id": subject,
                                      "starts_at": FRIDAY_10AM.isoformat(), "planned_minutes": 60,
                                      "actual_minutes": minutes})
    assert api.call("GET", "state")[1]["progress"]["minutes_studied"] == 65


@pytest.mark.parametrize("route", ["tasks/1", "sessions/1", "subjects/1"])
def test_requests_without_sign_in_are_rejected(api, route):
    assert api.call("DELETE", route)[0] == 401


def test_unknown_route_returns_not_found(api):
    api.sign_up_and_in()
    assert api.call("GET", "nothing-here")[0] == 404


def test_bb21_nfr01_dashboard_with_10_subjects_and_100_tasks_loads_within_3_seconds(api):
    api.sign_up_and_in()
    subjects = [add_subject(api, f"Subject {n}") for n in range(10)]
    for number in range(100):
        add_task(api, subjects[number % 10], title=f"Task {number}")
    for _ in range(LOADS):
        started = time.perf_counter()
        status, state = api.call("GET", "state")
        assert status == 200 and len(state["tasks"]) == 100
        assert time.perf_counter() - started < DASHBOARD_LIMIT_SECONDS
