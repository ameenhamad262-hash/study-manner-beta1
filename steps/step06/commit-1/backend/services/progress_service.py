"""Progress summary (US-08).

Calculated from the saved tasks and sessions on every request, so there is no
second running total to keep in step.
"""
from backend.models.task_status import COMPLETED


def summarise(tasks, sessions):
    """Return the completed-task count, recorded-session count and total actual minutes.

    A session with no recorded time adds nothing: planned minutes never count
    as time studied (risk R-05).
    """
    recorded = [session for session in sessions if session.get("actual_minutes") is not None]
    return {
        "completed_tasks": sum(1 for task in tasks if task.get("status") == COMPLETED),
        "recorded_sessions": len(recorded),
        "minutes_studied": sum(session["actual_minutes"] for session in recorded),
    }


class ProgressService:
    """Builds the progress summary for a student from the repositories."""

    def __init__(self, tasks, sessions):
        self.tasks = tasks
        self.sessions = sessions

    def summary(self, student_id):
        """Return the student's progress summary."""
        return summarise(self.tasks.find_by_student_id(student_id), self.sessions.find_by_student_id(student_id))
