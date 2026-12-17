"""Study task and exam rules (US-04, state machine SM-01, sequence diagram SD-01).

TaskService tells registered observers when a task is saved. ReminderService
is one observer: it issues or resets reminders without TaskService knowing
how reminders work (Observer pattern, Week 8).
"""
from backend.errors import NotFoundError, ValidationError
from backend.models import task_status
from backend.validation import parse_datetime, require_choice, require_id, require_text, to_iso


class TaskService:
    """Validates, creates, updates and deletes a student's tasks."""

    def __init__(self, tasks, subjects, clock):
        self.tasks = tasks
        self.subjects = subjects
        self.clock = clock
        self.observers = []

    def subscribe(self, observer):
        """Register an object with a task_saved(student_id, task_id, deadline_changed) method."""
        self.observers.append(observer)

    def _notify(self, student_id, task_id, deadline_changed):
        for observer in self.observers:
            observer.task_saved(student_id, task_id, deadline_changed)

    def get_tasks(self, student_id):
        """Return the student's active tasks (Part A 5.5: getTasks)."""
        return self.tasks.find_by_student_id(student_id)

    def _clean_details(self, student_id, details):
        """Check the form fields shared by create and update. Returns the fields to save."""
        subject_id = require_id(details.get("subject_id"), "Subject")
        title = require_text(details.get("title"), "Title")
        if not self.subjects.exists_for_student(subject_id, student_id):
            raise ValidationError("Choose one of your own subjects.")
        return {
            "title": title,
            "subject_id": subject_id,
            "kind": require_choice(details.get("kind", "Assignment"), "Type", task_status.TASK_KINDS),
            "priority": require_choice(details.get("priority", "Medium"), "Priority", task_status.PRIORITIES),
            "deadline": to_iso(parse_datetime(details.get("deadline"), "Deadline")),
            "reminder_enabled": 1 if details.get("reminder_enabled") else 0,
        }

    def validate_and_create_task(self, student_id, details):
        """Save a new task as Pending (SD-01). Nothing is saved if a check fails."""
        task = self._clean_details(student_id, details)
        task["status"] = task_status.PENDING
        self.tasks.save_task(student_id, task, to_iso(self.clock()))
        self._notify(student_id, None, deadline_changed=False)

    def update_task(self, student_id, task_id, details):
        """Change a task's details or status, following the allowed transitions in SM-01."""
        current = self.tasks.find_owned(task_id, student_id)
        if not current:
            raise NotFoundError("Task not found in your account.")
        task = self._clean_details(student_id, details)
        new_status = require_choice(details.get("status", current["status"]), "Status", task_status.ALL_STATUSES)
        if not task_status.can_change(current["status"], new_status):
            raise ValidationError(f"A task cannot move from {current['status']} to {new_status}.")
        task["status"] = new_status
        deadline_changed = task["deadline"] != current["deadline"]
        # A revised deadline gets a fresh deadline-crossing check (SM-01).
        crossed = 0 if deadline_changed else current["crossed"]
        self.tasks.update_task(task_id, student_id, task, crossed)
        self._notify(student_id, task_id, deadline_changed)

    def delete_task(self, student_id, task_id):
        """Remove a task from active work. The row is kept for session history."""
        if not self.tasks.find_owned(task_id, student_id):
            raise NotFoundError("Task not found in your account.")
        self.tasks.soft_delete(task_id, student_id)

    def refresh_overdue(self, student_id):
        """Mark unfinished tasks past their deadline as Overdue."""
        self.tasks.mark_overdue(student_id, to_iso(self.clock()))
