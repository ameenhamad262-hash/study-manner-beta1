"""Request handling for reminders (UC-07)."""
from backend.http import ok


class ReminderController:
    """Passes reminder requests to ReminderService."""

    def __init__(self, reminder_service):
        self.reminders = reminder_service

    def mark_read(self, request):
        self.reminders.mark_read(request.student["id"], request.record_id)
        return ok()
