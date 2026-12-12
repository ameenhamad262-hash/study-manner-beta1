"""Request handling for study sessions (UC-05, SD-02)."""
from backend.http import ok


class SessionController:
    """Passes study-session requests to ScheduleService."""

    def __init__(self, schedule_service):
        self.schedule = schedule_service

    def create(self, request):
        self.schedule.plan_session(request.student["id"], request.body)
        return ok()

    def update(self, request):
        self.schedule.update_session(request.student["id"], request.record_id, request.body)
        return ok()

    def record_minutes(self, request):
        self.schedule.record_minutes(request.student["id"], request.record_id, request.body.get("actual_minutes"))
        return ok()

    def delete(self, request):
        self.schedule.delete_session(request.student["id"], request.record_id)
        return ok()
