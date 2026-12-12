"""Unit tests for ProgressService (US-08, risk R-05). Owner: Rawaz."""
import random

import pytest

from backend.models import task_status
from backend.services.progress_service import summarise
from tests.conftest import create_task

ACCURACY_CASES = 20
REQUIRED_MATCHES = 19


def test_empty_account_gives_zero_summary():
    assert summarise([], []) == {"completed_tasks": 0, "recorded_sessions": 0, "minutes_studied": 0}


def test_two_sessions_of_40_and_25_minutes_give_65():
    sessions = [{"actual_minutes": 40}, {"actual_minutes": 25}]
    assert summarise([], sessions)["minutes_studied"] == 65
    assert summarise([], sessions)["recorded_sessions"] == 2


def test_session_with_no_recorded_time_adds_nothing():
    sessions = [{"actual_minutes": None, "planned_minutes": 60}, {"actual_minutes": 0}]
    summary = summarise([], sessions)
    assert summary["minutes_studied"] == 0 and summary["recorded_sessions"] == 1


@pytest.mark.parametrize("statuses, expected", [
    ([], 0),
    ([task_status.COMPLETED], 1),
    ([task_status.COMPLETED, task_status.PENDING, task_status.CANCELLED, task_status.COMPLETED], 2),
])
def test_completed_task_count(statuses, expected):
    assert summarise([{"status": s} for s in statuses], [])["completed_tasks"] == expected


def test_twenty_prepared_cases_match_hand_worked_results():
    """US-08 AC3: at least 19 of 20 summaries match. Each case is worked out independently below."""
    generator = random.Random(301)
    matches = 0
    for _ in range(ACCURACY_CASES):
        tasks = [{"status": generator.choice(task_status.ALL_STATUSES)} for _ in range(generator.randint(0, 8))]
        minutes = [generator.choice([None, 0, 15, 25, 40, 60]) for _ in range(generator.randint(0, 6))]
        expected = {
            "completed_tasks": [t["status"] for t in tasks].count(task_status.COMPLETED),
            "recorded_sessions": len([m for m in minutes if m is not None]),
            "minutes_studied": sum(m for m in minutes if m is not None),
        }
        if summarise(tasks, [{"actual_minutes": m} for m in minutes]) == expected:
            matches += 1
    assert matches >= REQUIRED_MATCHES


# Test on a teammate's module (Ahmed's TaskService and the repositories), added through Rawaz's PR.
def test_deleted_completed_task_is_not_counted(tasks, progress, student, subject_id):
    task = create_task(tasks, student["id"], subject_id)
    tasks.update_task(student["id"], task["id"], {**task, "status": task_status.IN_PROGRESS})
    tasks.update_task(student["id"], task["id"], {**task, "status": task_status.COMPLETED})
    assert progress.summary(student["id"])["completed_tasks"] == 1
    tasks.delete_task(student["id"], task["id"])
    assert progress.summary(student["id"])["completed_tasks"] == 0
