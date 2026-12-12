"""Data access for study sessions (table: study_sessions)."""


class SessionRepository:
    """Saves, finds and updates a student's planned study sessions."""

    def __init__(self, db):
        self.db = db

    def find_by_student_id(self, student_id):
        """Return the student's sessions in start-time order, with subject and linked task names."""
        return self.db.fetch_all(
            "SELECT x.*, s.name AS subject, t.title AS task_title FROM study_sessions x "
            "JOIN subjects s ON s.id = x.subject_id LEFT JOIN tasks t ON t.id = x.task_id "
            "WHERE x.user_id = ? ORDER BY x.starts_at",
            (student_id,),
        )

    def find_owned(self, session_id, student_id):
        """Return one of the student's sessions, or None."""
        return self.db.fetch_one(
            "SELECT * FROM study_sessions WHERE id = ? AND user_id = ?", (session_id, student_id)
        )

    def save_session(self, student_id, session):
        """Insert a planned session (Part A 5.5: saveSession)."""
        self.db.execute(
            "INSERT INTO study_sessions(user_id, title, subject_id, task_id, starts_at, planned_minutes, "
            "actual_minutes) VALUES(?, ?, ?, ?, ?, ?, ?)",
            (student_id, session["title"], session["subject_id"], session["task_id"],
             session["starts_at"], session["planned_minutes"], session["actual_minutes"]),
        )

    def update_session(self, session_id, student_id, session):
        """Update a planned session."""
        self.db.execute(
            "UPDATE study_sessions SET title = ?, subject_id = ?, task_id = ?, starts_at = ?, "
            "planned_minutes = ?, actual_minutes = ? WHERE id = ? AND user_id = ?",
            (session["title"], session["subject_id"], session["task_id"], session["starts_at"],
             session["planned_minutes"], session["actual_minutes"], session_id, student_id),
        )

    def set_actual_minutes(self, session_id, student_id, minutes):
        """Record the minutes actually studied (Part A 5.5: setActualMinutes)."""
        self.db.execute(
            "UPDATE study_sessions SET actual_minutes = ? WHERE id = ? AND user_id = ?",
            (minutes, session_id, student_id),
        )

    def delete(self, session_id, student_id):
        """Delete one of the student's sessions."""
        self.db.execute("DELETE FROM study_sessions WHERE id = ? AND user_id = ?", (session_id, student_id))
