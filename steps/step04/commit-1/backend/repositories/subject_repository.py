"""Data access for subjects (table: subjects). Every query is filtered by the student's ID."""
from backend.database import INTEGRITY_ERRORS
from backend.errors import DuplicateRecordError


class SubjectRepository:
    """Saves, lists and deletes a student's subjects."""

    def __init__(self, db):
        self.db = db

    def find_by_student_id(self, student_id):
        """Return the student's subjects in name order."""
        return self.db.fetch_all("SELECT id, name FROM subjects WHERE user_id = ? ORDER BY name", (student_id,))

    def exists_for_student(self, subject_id, student_id):
        """Return True if the subject belongs to the student (Part A 5.5)."""
        return self.db.fetch_one(
            "SELECT 1 AS found FROM subjects WHERE id = ? AND user_id = ?", (subject_id, student_id)
        ) is not None

    def add(self, student_id, name):
        """Save a subject. Raises DuplicateRecordError if the student already has it."""
        try:
            self.db.execute("INSERT INTO subjects(user_id, name) VALUES(?, ?)", (student_id, name))
        except INTEGRITY_ERRORS:
            raise DuplicateRecordError("That subject already exists.") from None

    def has_linked_work(self, subject_id):
        """Return True if any task or study session still refers to the subject."""
        return self.db.fetch_one(
            "SELECT 1 AS found FROM tasks WHERE subject_id = ? "
            "UNION ALL SELECT 1 FROM study_sessions WHERE subject_id = ? LIMIT 1",
            (subject_id, subject_id),
        ) is not None

    def delete(self, subject_id, student_id):
        """Delete one of the student's subjects."""
        self.db.execute("DELETE FROM subjects WHERE id = ? AND user_id = ?", (subject_id, student_id))
