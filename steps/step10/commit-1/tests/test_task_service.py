"""Unit tests for SubjectService and TaskService (US-03, US-04, SM-01). Owner: Ahmed."""
import pytest

from backend.errors import NotFoundError, ValidationError
from backend.models import task_status
from tests.conftest import FRIDAY_10AM, create_student, create_subject, create_task

TASK_LIMIT = 100
SUBJECT_LIMIT = 10


def test_account_holds_ten_subjects(subjects, student):
    for number in range(SUBJECT_LIMIT):
        create_subject(subjects, student["id"], f"Subject {number}")
    assert len(subjects.get_subjects(student["id"])) == SUBJECT_LIMIT


def test_duplicate_subject_name_is_rejected(subjects, tasks, student, subject_id):
    with pytest.raises(ValidationError):
        subjects.add_subject(student["id"], "Mathematics")


def test_deleting_unused_subject_removes_it(subjects, tasks, student, subject_id):
    subjects.delete_subject(student["id"], subject_id)
    assert subjects.get_subjects(student["id"]) == []


def test_subject_whose_tasks_were_all_deleted_can_be_deleted(subjects, tasks, student, subject_id):
    """Regression test for BUG-05."""
    task = create_task(tasks, student["id"], subject_id)
    tasks.delete_task(student["id"], task["id"])
    subjects.delete_subject(student["id"], subject_id)
    assert subjects.get_subjects(student["id"]) == []


def test_subject_with_active_task_cannot_be_deleted(subjects, tasks, student, subject_id):
    create_task(tasks, student["id"], subject_id)
    with pytest.raises(ValidationError):
        subjects.delete_subject(student["id"], subject_id)


def test_new_task_is_saved_as_pending(subjects, tasks, student, subject_id):
    task = create_task(tasks, student["id"], subject_id)
    assert task["status"] == task_status.PENDING and task["subject"] == "Mathematics"


@pytest.mark.parametrize("change, message", [
    ({"title": ""}, "Title"),
    ({"subject_id": 999}, "own subjects"),
    ({"deadline": "not a date"}, "deadline"),
    ({"priority": "Urgent"}, "Priority"),
])
def test_invalid_task_details_save_nothing(tasks, student, subject_id, change, message):
    details = {"title": "Essay", "subject_id": subject_id, "deadline": FRIDAY_10AM.isoformat(), **change}
    with pytest.raises(ValidationError, match=message):
        tasks.validate_and_create_task(student["id"], details)
    assert tasks.get_tasks(student["id"]) == []


def test_account_holds_one_hundred_tasks(subjects, tasks, student, subject_id):
    for number in range(TASK_LIMIT):
        create_task(tasks, student["id"], subject_id, title=f"Task {number}")
    assert len(tasks.get_tasks(student["id"])) == TASK_LIMIT


@pytest.mark.parametrize("start, target, allowed", [
    (task_status.PENDING, task_status.IN_PROGRESS, True),
    (task_status.PENDING, task_status.COMPLETED, False),
    (task_status.IN_PROGRESS, task_status.COMPLETED, True),
    (task_status.COMPLETED, task_status.PENDING, False),
    (task_status.OVERDUE, task_status.IN_PROGRESS, True),
    (task_status.PENDING, task_status.OVERDUE, False),
])
def test_status_transitions_follow_state_machine(start, target, allowed):
    assert task_status.can_change(start, target) is allowed


def test_marking_in_progress_task_complete(subjects, tasks, student, subject_id):
    task = create_task(tasks, student["id"], subject_id)
    tasks.update_task(student["id"], task["id"], {**task, "status": task_status.IN_PROGRESS})
    tasks.update_task(student["id"], task["id"], {**task, "status": task_status.COMPLETED})
    assert tasks.get_tasks(student["id"])[0]["status"] == task_status.COMPLETED


def test_deleted_task_leaves_active_list(subjects, tasks, student, subject_id):
    task = create_task(tasks, student["id"], subject_id)
    tasks.delete_task(student["id"], task["id"])
    assert tasks.get_tasks(student["id"]) == []


def test_task_goes_overdue_once_deadline_passes(subjects, tasks, student, subject_id, clock):
    create_task(tasks, student["id"], subject_id)
    clock.set(FRIDAY_10AM)
    tasks.refresh_overdue(student["id"])
    assert tasks.get_tasks(student["id"])[0]["status"] == task_status.OVERDUE


# Test on a teammate's module (Alaa's AuthService), added through Ahmed's PR.
def test_another_student_cannot_change_my_task(auth, tasks, student, subject_id):
    task = create_task(tasks, student["id"], subject_id)
    other = create_student(auth, email="ali@example.com", name="Ali")
    with pytest.raises(NotFoundError):
        tasks.delete_task(other["id"], task["id"])
