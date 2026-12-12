"""Study session rules (US-05, sequence diagram SD-02).

Planned and actual minutes are kept apart, so progress only ever counts time
the student really studied (risk R-05). Moving a session never changes the
deadline of its linked task.
"""
from backend.config import MAX_MINUTES
from backend.errors import NotFoundError, ValidationError
from backend.validation import optional_int, parse_datetime, require_id, require_int, require_text, to_iso

MIN_PLANNED_MINUTES = 1


class ScheduleService:
    """Plans, moves, records and deletes a student's study sessions."""

    def __init__(self, sessions, subjects, tasks):
        self.sessions = sessions
        self.subjects = subjects
        self.tasks = tasks

    def get_sessions(self, student_id):
        """Return the student's sessions."""
        return self.sessions.find_by_student_id(student_id)

    def _clean_details(self, student_id, details):
        subject_id = require_id(details.get("subject_id"), "Subject")
        if not self.subjects.exists_for_student(subject_id, student_id):
            raise ValidationError("Choose one of your own subjects.")
        task_id = details.get("task_id") or None
        if task_id is not None:
            task_id = require_id(task_id, "Linked task")
            task = self.tasks.find_owned(task_id, student_id)
            if not task:
                raise ValidationError("Choose one of your own tasks.")
            if task["subject_id"] != subject_id:
                raise ValidationError("The linked task must belong to the selected subject.")
        return {
            "title": require_text(details.get("title"), "Title"),
            "subject_id": subject_id,
            "task_id": task_id,
            "starts_at": to_iso(parse_datetime(details.get("starts_at"), "Start time")),
            "planned_minutes": require_int(details.get("planned_minutes"), "Planned minutes", MIN_PLANNED_MINUTES),
            "actual_minutes": optional_int(details.get("actual_minutes"), "Actual minutes"),
        }

    def plan_session(self, student_id, details):
        """Save a new session (Part A 5.5: planSession)."""
        self.sessions.save_session(student_id, self._clean_details(student_id, details))

    def update_session(self, student_id, session_id, details):
        """Move or edit a session. Its linked task keeps its own deadline."""
        self._require_owned(student_id, session_id)
        self.sessions.update_session(session_id, student_id, self._clean_details(student_id, details))

    def record_minutes(self, student_id, session_id, minutes):
        """Record the minutes actually studied (Part A 5.5: recordMinutes). Saving twice overwrites."""
        self._require_owned(student_id, session_id)
        self.sessions.set_actual_minutes(
            session_id, student_id, require_int(minutes, "Actual minutes", 0, MAX_MINUTES)
        )

    def delete_session(self, student_id, session_id):
        """Delete one of the student's sessions."""
        self._require_owned(student_id, session_id)
        self.sessions.delete(session_id, student_id)

    def _require_owned(self, student_id, session_id):
        if not self.sessions.find_owned(session_id, student_id):
            raise NotFoundError("Study session not found in your account.")
