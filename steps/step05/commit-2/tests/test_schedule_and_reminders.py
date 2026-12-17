"""Unit tests for ScheduleService and ReminderService (US-05, US-07, SD-02, SD-03). Owner: Ameen."""
from datetime import timedelta

import pytest

from backend.errors import NotFoundError, ValidationError
from backend.models import task_status
from backend.services.reminder_service import reminder_due_at
from tests.conftest import FRIDAY_10AM, MONDAY_9AM, create_task

THURSDAY_10AM = FRIDAY_10AM - timedelta(hours=24)
THURSDAY_6PM = FRIDAY_10AM - timedelta(hours=16)


def plan(schedule, student_id, subject_id, **overrides):
    details = {"title": "Algebra revision", "subject_id": subject_id,
               "starts_at": MONDAY_9AM.isoformat(), "planned_minutes": 60, **overrides}
    schedule.plan_session(student_id, details)
    return schedule.get_sessions(student_id)[-1]


def test_planned_session_appears_in_schedule(schedule, tasks, subjects, student, subject_id):
    session = plan(schedule, student["id"], subject_id)
    assert session["planned_minutes"] == 60 and session["actual_minutes"] is None


def test_recording_minutes_twice_keeps_one_session_with_last_value(schedule, tasks, subjects, student, subject_id):
    session = plan(schedule, student["id"], subject_id)
    schedule.record_minutes(student["id"], session["id"], 40)
    schedule.record_minutes(student["id"], session["id"], 40)
    sessions = schedule.get_sessions(student["id"])
    assert len(sessions) == 1 and sessions[0]["actual_minutes"] == 40


@pytest.mark.parametrize("minutes", [-1, "abc", 10081])
def test_invalid_actual_minutes_keep_previous_value(schedule, tasks, subjects, student, subject_id, minutes):
    session = plan(schedule, student["id"], subject_id, actual_minutes=25)
    with pytest.raises(ValidationError):
        schedule.record_minutes(student["id"], session["id"], minutes)
    assert schedule.get_sessions(student["id"])[0]["actual_minutes"] == 25


def test_moving_session_leaves_linked_task_deadline_unchanged(schedule, tasks, subjects, student, subject_id):
    task = create_task(tasks, student["id"], subject_id)
    session = plan(schedule, student["id"], subject_id, task_id=task["id"])
    schedule.update_session(student["id"], session["id"], {
        **session, "starts_at": (MONDAY_9AM + timedelta(days=1)).isoformat()})
    assert tasks.get_tasks(student["id"])[0]["deadline"] == task["deadline"]


def test_session_cannot_link_a_task_from_another_subject(schedule, tasks, subjects, student, subject_id):
    task = create_task(tasks, student["id"], subject_id)
    subjects.add_subject(student["id"], "Physics")
    physics = next(s["id"] for s in subjects.get_subjects(student["id"]) if s["name"] == "Physics")
    with pytest.raises(ValidationError):
        plan(schedule, student["id"], physics, task_id=task["id"])


def test_account_stores_thirty_sessions(schedule, tasks, subjects, student, subject_id):
    for number in range(30):
        plan(schedule, student["id"], subject_id, title=f"Session {number}")
    assert len(schedule.get_sessions(student["id"])) == 30


@pytest.mark.parametrize("created, expected", [
    (MONDAY_9AM, THURSDAY_10AM),     # saved more than 24 h ahead: due 24 h before
    (THURSDAY_6PM, THURSDAY_6PM),    # saved less than 24 h ahead: due straight away
    (FRIDAY_10AM, None),             # already due when saved: no reminder
])
def test_reminder_due_time(created, expected):
    assert reminder_due_at(created, FRIDAY_10AM) == expected


def test_exam_entered_monday_gets_reminder_on_thursday_at_10(reminders, tasks, student, subject_id, clock):
    create_task(tasks, student["id"], subject_id)
    assert reminders.issue_due(student["id"]) == 0
    clock.set(THURSDAY_10AM)
    reminders.issue_due(student["id"])
    reminders = reminders.get_reminders(student["id"])
    assert len(reminders) == 1 and reminders[0]["created_at"] == "2026-12-10T10:00:00+00:00"


def test_late_entered_exam_gets_reminder_immediately(reminders, tasks, student, subject_id, clock):
    clock.set(THURSDAY_6PM)
    create_task(tasks, student["id"], subject_id)
    assert len(reminders.get_reminders(student["id"])) == 1


def test_signed_out_student_gets_missed_reminder_at_next_sign_in(reminders, tasks, student, subject_id, clock):
    """Regression test for BUG-01: the student first opens the app after the exam."""
    create_task(tasks, student["id"], subject_id)
    clock.set(FRIDAY_10AM + timedelta(hours=3))
    reminders.issue_due(student["id"])
    reminders.issue_due(student["id"])
    reminders = reminders.get_reminders(student["id"])
    assert len(reminders) == 1 and reminders[0]["created_at"] == "2026-12-10T10:00:00+00:00"


@pytest.mark.parametrize("status", [task_status.COMPLETED, task_status.CANCELLED])
def test_finished_task_gets_no_reminder(reminders, tasks, student, subject_id, clock, status):
    task = create_task(tasks, student["id"], subject_id)
    tasks.update_task(student["id"], task["id"], {**task, "status": task_status.IN_PROGRESS})
    tasks.update_task(student["id"], task["id"], {**task, "status": status})
    clock.set(THURSDAY_10AM)
    reminders.issue_due(student["id"])
    assert reminders.get_reminders(student["id"]) == []


def test_reminders_off_gives_no_reminder(reminders, tasks, student, subject_id, clock):
    create_task(tasks, student["id"], subject_id, reminder=False)
    clock.set(THURSDAY_10AM)
    reminders.issue_due(student["id"])
    assert reminders.get_reminders(student["id"]) == []


def test_moved_deadline_gets_a_new_reminder(reminders, tasks, student, subject_id, clock):
    """Regression test for BUG-02."""
    clock.set(THURSDAY_6PM)
    task = create_task(tasks, student["id"], subject_id)
    new_deadline = FRIDAY_10AM + timedelta(days=7)
    tasks.update_task(student["id"], task["id"], {**task, "deadline": new_deadline.isoformat()})
    assert reminders.get_reminders(student["id"]) == []
    clock.set(new_deadline - timedelta(hours=24))
    reminders.issue_due(student["id"])
    assert len(reminders.get_reminders(student["id"])) == 1


def test_marking_someone_elses_reminder_read_is_rejected(reminders, student):
    with pytest.raises(NotFoundError):
        reminders.mark_read(student["id"], 12345)


# Test on a teammate's module (Ahmed's TaskService), added through Ameen's PR.
def test_editing_task_without_deadline_change_keeps_its_reminder(reminders, tasks, student, subject_id, clock):
    clock.set(THURSDAY_6PM)
    task = create_task(tasks, student["id"], subject_id)
    tasks.update_task(student["id"], task["id"], {**task, "title": "Maths final exam"})
    assert len(reminders.get_reminders(student["id"])) == 1
