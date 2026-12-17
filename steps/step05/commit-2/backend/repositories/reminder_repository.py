"""Data access for reminders (table: reminders).

The reminders table has a unique task_id, so a task can never get two
reminders, even if two requests issue one at the same moment (Part A SD-03).
"""


class ReminderRepository:
    """Saves, lists and updates a student's reminders."""

    def __init__(self, db):
        self.db = db

    def issue_if_eligible(self, task_id, student_id, due_at_iso):
        """Create the reminder for a task unless it already has one (Part A 5.5: issueIfEligible)."""
        self.db.execute(
            "INSERT INTO reminders(task_id, user_id, created_at) VALUES(?, ?, ?) "
            "ON CONFLICT (task_id) DO NOTHING",
            (task_id, student_id, due_at_iso),
        )

    def find_by_student_id(self, student_id):
        """Return the student's reminders for tasks that are not deleted, newest first."""
        return self.db.fetch_all(
            "SELECT r.id, r.task_id, r.created_at, r.read_at, t.title, t.deadline FROM reminders r "
            "JOIN tasks t ON t.id = r.task_id WHERE r.user_id = ? AND t.deleted = 0 "
            "ORDER BY r.created_at DESC",
            (student_id,),
        )

    def delete_for_task(self, task_id, student_id):
        """Remove a task's reminder so a revised deadline can get a new one."""
        self.db.execute("DELETE FROM reminders WHERE task_id = ? AND user_id = ?", (task_id, student_id))

    def mark_read(self, reminder_id, student_id, now_iso):
        """Mark one reminder as read. Returns True if the reminder belongs to the student."""
        cursor = self.db.execute(
            "UPDATE reminders SET read_at = ? WHERE id = ? AND user_id = ?", (now_iso, reminder_id, student_id)
        )
        return cursor.rowcount > 0
