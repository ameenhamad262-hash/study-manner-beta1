"""Request handling for subjects (UC-03)."""
from backend.http import ok


class SubjectController:
    """Passes subject requests to SubjectService."""

    def __init__(self, subject_service):
        self.subjects = subject_service

    def create(self, request):
        self.subjects.add_subject(request.student["id"], request.body.get("name"))
        return ok()

    def delete(self, request):
        self.subjects.delete_subject(request.student["id"], request.record_id)
        return ok()
