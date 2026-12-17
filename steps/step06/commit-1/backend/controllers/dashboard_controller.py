"""The dashboard request: everything the client shows after sign-in (UC-02, UC-08)."""
from backend.http import Response
from backend.models import task_status

# The client builds its status menus from these, so the rules live in one place (SM-01).
TASK_RULES = {
    "transitions": {status: list(targets) for status, targets in task_status.ALLOWED_TRANSITIONS.items()},
    "kinds": list(task_status.TASK_KINDS),
    "priorities": list(task_status.PRIORITIES),
}


class DashboardController:
    """Collects the student's subjects, tasks, sessions, reminders and progress in one response."""

    def __init__(self, subject_service, task_service, schedule_service, reminder_service, progress_service):
        self.subjects = subject_service
        self.tasks = task_service
        self.schedule = schedule_service
        self.reminders = reminder_service
        self.progress = progress_service

    def state(self, request):
        student = request.student
        student_id = student["id"]
        return Response({
            "user": {"id": student_id, "name": student["name"], "email": student["email"]},
            "subjects": self.subjects.get_subjects(student_id),
            "tasks": self.tasks.get_tasks(student_id),
            "sessions": self.schedule.get_sessions(student_id),
            "reminders": self.reminders.get_reminders(student_id),
            "progress": self.progress.summary(student_id),
            "rules": TASK_RULES,
        })
