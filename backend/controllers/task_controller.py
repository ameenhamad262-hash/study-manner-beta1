"""Request handling for study tasks and exams (UC-04, SD-01).

The student ID always comes from the signed-in session, never from the form,
so a student cannot create or change work in another account.
"""
from backend.http import Response, ok


class TaskController:
    """Passes task requests to TaskService (Part A 5.5: loadTasks, submitTask)."""

    def __init__(self, task_service):
        self.tasks = task_service

    def load_tasks(self, request):
        return Response({"tasks": self.tasks.get_tasks(request.student["id"])})

    def submit_task(self, request):
        self.tasks.validate_and_create_task(request.student["id"], request.body)
        return ok()

    def update(self, request):
        self.tasks.update_task(request.student["id"], request.record_id, request.body)
        return ok()

    def delete(self, request):
        self.tasks.delete_task(request.student["id"], request.record_id)
        return ok()
