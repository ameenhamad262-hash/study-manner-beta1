"""Data access for study tasks (table: tasks).

A deleted task keeps its row with deleted = 1, so linked session history stays
(Part A 5.3). Every query is filtered by the student's ID (risk R-04).
"""
from backend.models.task_status import IN_PROGRESS, OVERDUE, PENDING, UNFINISHED_STATUSES

TASK_COLUMNS = "title, subject_id, kind, priority, deadline, status, reminder_enabled"


class TaskRepository:
    """Saves, finds and updates a student's study tasks."""

    def __init__(self, db):
        self.db = db

    def find_by_student_id(self, student_id):
        """Return the student's active (not deleted) tasks, earliest deadline first."""
        return self.db.fetch_all(
            "SELECT t.*, s.name AS subject FROM tasks t JOIN subjects s ON s.id = t.subject_id "
            "WHERE t.user_id = ? AND t.deleted = 0 ORDER BY t.deadline",
            (student_id,),
        )

    def find_owned(self, task_id, student_id):
        """Return one of the student's active tasks, or None."""
        return self.db.fetch_one(
            "SELECT * FROM tasks WHERE id = ? AND user_id = ? AND deleted = 0", (task_id, student_id)
        )

    def save_task(self, student_id, task, created_at_iso):
        """Insert a new task. `task` holds the checked fields named in TASK_COLUMNS."""
        self.db.execute(
            f"INSERT INTO tasks(user_id, {TASK_COLUMNS}, created_at) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (student_id, task["title"], task["subject_id"], task["kind"], task["priority"],
             task["deadline"], task["status"], task["reminder_enabled"], created_at_iso),
        )

    def update_task(self, task_id, student_id, task, crossed):
        """Update an existing task. `crossed` records whether its deadline crossing was handled."""
        self.db.execute(
            "UPDATE tasks SET title = ?, subject_id = ?, kind = ?, priority = ?, deadline = ?, "
            "status = ?, reminder_enabled = ?, crossed = ? WHERE id = ? AND user_id = ?",
            (task["title"], task["subject_id"], task["kind"], task["priority"], task["deadline"],
             task["status"], task["reminder_enabled"], crossed, task_id, student_id),
        )

    def soft_delete(self, task_id, student_id):
        """Hide a task from active lists, reminders and progress."""
        self.db.execute("UPDATE tasks SET deleted = 1 WHERE id = ? AND user_id = ?", (task_id, student_id))

    def mark_overdue(self, student_id, now_iso):
        """Mark unfinished tasks whose deadline has passed as Overdue, once per deadline."""
        self.db.execute(
            f"UPDATE tasks SET status = '{OVERDUE}', crossed = 1 WHERE user_id = ? AND deleted = 0 "
            f"AND crossed = 0 AND status IN ('{PENDING}', '{IN_PROGRESS}') AND deadline <= ?",
            (student_id, now_iso),
        )

    def find_due_candidates(self, student_id, latest_deadline_iso):
        """Return unfinished tasks with reminders on, no reminder yet, and a deadline
        no later than latest_deadline_iso (Part A 5.5: findDueCandidates)."""
        placeholders = ", ".join("?" for _ in UNFINISHED_STATUSES)
        return self.db.fetch_all(
            "SELECT id, deadline, created_at FROM tasks "
            f"WHERE user_id = ? AND deleted = 0 AND reminder_enabled = 1 AND status IN ({placeholders}) "
            "AND deadline <= ? AND id NOT IN (SELECT task_id FROM reminders WHERE user_id = ?)",
            (student_id, *UNFINISHED_STATUSES, latest_deadline_iso, student_id),
        )
