"""Deadline reminders (US-07, sequence diagram SD-03).

A reminder is due at the later of the task's creation time and its deadline
minus the lead time. Vercel has no always-running scheduler, so issue_due runs
at the start of every signed-in request and whenever a task is saved: a
student who was signed out when the reminder became due finds it at their next
sign-in, stamped with the time it became due.
"""
from backend.config import REMINDER_LEAD_TIME
from backend.errors import NotFoundError
from backend.validation import from_iso, to_iso


class ReminderService:
    """Issues, resets and lists reminders. Observes TaskService for task saves."""

    def __init__(self, tasks, reminders, clock):
        self.tasks = tasks
        self.reminders = reminders
        self.clock = clock

    def issue_due(self, student_id):
        """Create every reminder that is due now. Returns how many tasks were eligible."""
        now = self.clock()
        candidates = self.tasks.find_due_candidates(student_id, to_iso(now + REMINDER_LEAD_TIME))
        issued = 0
        for task in candidates:
            due_at = reminder_due_at(from_iso(task["created_at"]), from_iso(task["deadline"]))
            if due_at is not None and due_at <= now:
                self.reminders.issue_if_eligible(task["id"], student_id, to_iso(due_at))
                issued += 1
        return issued

    def task_saved(self, student_id, task_id, deadline_changed):
        """Observer callback from TaskService. A moved deadline gets a new reminder (BUG-02)."""
        if deadline_changed and task_id is not None:
            self.reminders.delete_for_task(task_id, student_id)
        self.issue_due(student_id)

    def get_reminders(self, student_id):
        """Return the student's reminders."""
        return self.reminders.find_by_student_id(student_id)

    def mark_read(self, student_id, reminder_id):
        """Mark a reminder as read."""
        if not self.reminders.mark_read(reminder_id, student_id, to_iso(self.clock())):
            raise NotFoundError("Reminder not found in your account.")


def reminder_due_at(created_at, deadline):
    """Return when a task's reminder becomes due, or None if the task was already due when saved."""
    if deadline <= created_at:
        return None
    return max(created_at, deadline - REMINDER_LEAD_TIME)
