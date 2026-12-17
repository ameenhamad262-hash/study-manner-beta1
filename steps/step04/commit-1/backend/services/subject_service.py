"""Subject rules (US-03)."""
from backend.errors import NotFoundError, ValidationError
from backend.validation import require_text


class SubjectService:
    """Adds, lists and deletes a student's subjects."""

    def __init__(self, subjects):
        self.subjects = subjects

    def get_subjects(self, student_id):
        """Return the student's subjects."""
        return self.subjects.find_by_student_id(student_id)

    def add_subject(self, student_id, name):
        """Save a subject with a unique name for this student."""
        self.subjects.add(student_id, require_text(name, "Subject"))

    def delete_subject(self, student_id, subject_id):
        """Delete a subject that has no active tasks or study sessions."""
        if not self.subjects.exists_for_student(subject_id, student_id):
            raise NotFoundError("Subject not found in your account.")
        if self.subjects.has_linked_work(subject_id):
            raise ValidationError("This subject has tasks or study sessions and cannot be deleted.")
        self.subjects.delete(subject_id, student_id)
