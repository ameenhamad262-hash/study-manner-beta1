"""Composition root: builds the repositories, services, controllers and routes for one request.

This is the only place that decides which concrete classes are used, so
services receive their dependencies instead of creating them (Dependency
Inversion). Tests call build_router with an SQLite database and a fixed clock.
"""
from backend.clock import utc_now
from backend.controllers.auth_controller import AuthController
from backend.controllers.dashboard_controller import DashboardController
from backend.controllers.reminder_controller import ReminderController
from backend.controllers.session_controller import SessionController
from backend.controllers.subject_controller import SubjectController
from backend.controllers.task_controller import TaskController
from backend.repositories.login_repository import LoginRepository
from backend.repositories.reminder_repository import ReminderRepository
from backend.repositories.session_repository import SessionRepository
from backend.repositories.subject_repository import SubjectRepository
from backend.repositories.task_repository import TaskRepository
from backend.repositories.user_repository import UserRepository
from backend.router import PUBLIC, Router
from backend.services.auth_service import AuthService
from backend.services.password_hasher import PasswordHasher
from backend.services.progress_service import ProgressService
from backend.services.reminder_service import ReminderService
from backend.services.schedule_service import ScheduleService
from backend.services.subject_service import SubjectService
from backend.services.task_service import TaskService


def build_services(db, clock=utc_now):
    """Return the services wired to repositories on this database connection."""
    tasks = TaskRepository(db)
    subjects = SubjectRepository(db)
    sessions = SessionRepository(db)
    reminder_service = ReminderService(tasks, ReminderRepository(db), clock)
    task_service = TaskService(tasks, subjects, clock)
    task_service.subscribe(reminder_service)
    return {
        "auth": AuthService(UserRepository(db), LoginRepository(db), PasswordHasher(), clock),
        "subjects": SubjectService(subjects),
        "tasks": task_service,
        "schedule": ScheduleService(sessions, subjects, tasks),
        "reminders": reminder_service,
        "progress": ProgressService(tasks, sessions),
    }


def build_router(db, clock=utc_now):
    """Return a router with every API route registered."""
    services = build_services(db, clock)
    # Reminders first: a task that just went overdue still gets the reminder it was owed.
    router = Router(services["auth"], [services["reminders"].issue_due, services["tasks"].refresh_overdue])

    auth = AuthController(services["auth"])
    router.add("POST", "register", auth.register, public=PUBLIC)
    router.add("POST", "login", auth.login, public=PUBLIC)
    router.add("POST", "logout", auth.logout)

    dashboard = DashboardController(services["subjects"], services["tasks"], services["schedule"],
                                    services["reminders"], services["progress"])
    router.add("GET", "state", dashboard.state)

    subjects = SubjectController(services["subjects"])
    router.add("POST", "subjects", subjects.create)
    router.add("DELETE", "subjects", subjects.delete, with_id=True)

    tasks = TaskController(services["tasks"])
    router.add("GET", "tasks", tasks.load_tasks)
    router.add("POST", "tasks", tasks.submit_task)
    router.add("PUT", "tasks", tasks.update, with_id=True)
    router.add("DELETE", "tasks", tasks.delete, with_id=True)

    sessions = SessionController(services["schedule"])
    router.add("POST", "sessions", sessions.create)
    router.add("PUT", "sessions", sessions.update, with_id=True)
    router.add("PUT", "sessions", sessions.record_minutes, with_id=True, action="minutes")
    router.add("DELETE", "sessions", sessions.delete, with_id=True)

    reminders = ReminderController(services["reminders"])
    router.add("PUT", "reminders", reminders.mark_read, with_id=True)
    return router
