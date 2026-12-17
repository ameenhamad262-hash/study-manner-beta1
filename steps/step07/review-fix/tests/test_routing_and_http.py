"""Regression tests from Alaa's review of step 7: extra path segments and BUG-04."""
import io

import pytest

from backend.app import build_router
from backend.errors import NotFoundError, ValidationError
from backend.http import Request
from backend.web import StudyMannerHandler


def signed_in_token(router):
    """Register and sign in one student; return the session token."""
    router.dispatch(Request("POST", "register", {"name": "Sara", "email": "sara@example.com",
                                                 "password": "password1"}))
    response = router.dispatch(Request("POST", "login", {"email": "sara@example.com", "password": "password1"}))
    return response.cookie.split(";")[0].split("=", 1)[1]


def test_extra_path_segment_is_not_found_and_changes_nothing(db, clock):
    router = build_router(db, clock)
    token = signed_in_token(router)
    router.dispatch(Request("POST", "subjects", {"name": "Mathematics"}, token))
    subject_id = db.fetch_one("SELECT id FROM subjects")["id"]
    router.dispatch(Request("POST", "sessions", {"title": "Revision", "subject_id": subject_id,
                                                 "starts_at": "2026-12-14T10:00:00Z", "planned_minutes": 60},
                            token))
    session_id = db.fetch_one("SELECT id FROM study_sessions")["id"]

    with pytest.raises(NotFoundError):
        router.dispatch(Request("PUT", f"sessions/{session_id}/minutes/extra", {"actual_minutes": 45}, token))

    assert db.fetch_one("SELECT actual_minutes FROM study_sessions")["actual_minutes"] is None


class BodyThatMustNotBeRead(io.BytesIO):
    def read(self, *args):
        raise AssertionError("The body was read")


@pytest.mark.parametrize("length", ["-1", "-500"])
def test_negative_content_length_is_rejected_before_reading_the_body(length):
    handler = StudyMannerHandler.__new__(StudyMannerHandler)
    handler.headers = {"Content-Length": length}
    handler.rfile = BodyThatMustNotBeRead()

    with pytest.raises(ValidationError, match="too large"):
        handler._read_body("POST")
