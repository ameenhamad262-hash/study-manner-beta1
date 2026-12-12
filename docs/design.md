# Final design (Part B, Task 1)

## Final class diagram

GitHub renders this Mermaid diagram on the file page.

```mermaid
classDiagram
    direction LR
    class Router {
      +add(method, resource, handler)
      +dispatch(request) Response
    }
    class AuthController
    class TaskController {
      +load_tasks(request)
      +submit_task(request)
    }
    class SessionController
    class SubjectController
    class ReminderController
    class DashboardController {
      +state(request)
    }
    class AuthService {
      +register(name, email, password)
      +sign_in(email, password)
      +current_student(token)
    }
    class PasswordHasher {
      +hash(password, salt)
      +verify(password, salt, hash)
    }
    class SubjectService
    class TaskService {
      -observers
      +subscribe(observer)
      +validate_and_create_task(studentId, details)
      +update_task(studentId, taskId, details)
      +refresh_overdue(studentId)
    }
    class ScheduleService {
      +plan_session(studentId, details)
      +record_minutes(studentId, sessionId, minutes)
    }
    class ReminderService {
      +issue_due(studentId) int
      +task_saved(studentId, taskId, deadlineChanged)
    }
    class ProgressService {
      +summary(studentId)
    }
    class UserRepository
    class LoginRepository
    class SubjectRepository {
      +exists_for_student(subjectId, studentId)
    }
    class TaskRepository {
      +find_by_student_id(studentId)
      +save_task(studentId, task, createdAt)
      +find_due_candidates(studentId, latest)
    }
    class SessionRepository {
      +save_session(studentId, session)
      +set_actual_minutes(sessionId, studentId, minutes)
    }
    class ReminderRepository {
      +issue_if_eligible(taskId, studentId, dueAt)
    }
    class Database {
      <<interface>>
      +execute(sql, params)
    }
    class SQLiteDatabase
    class PostgresDatabase

    Router --> AuthService : checks sign-in
    Router --> AuthController
    Router --> TaskController
    Router --> SessionController
    Router --> SubjectController
    Router --> ReminderController
    Router --> DashboardController
    AuthController --> AuthService
    TaskController --> TaskService
    SessionController --> ScheduleService
    SubjectController --> SubjectService
    ReminderController --> ReminderService
    DashboardController --> ProgressService
    AuthService --> PasswordHasher
    AuthService --> UserRepository
    AuthService --> LoginRepository
    SubjectService --> SubjectRepository
    TaskService --> TaskRepository
    TaskService --> SubjectRepository
    TaskService o-- ReminderService : observer
    ScheduleService --> SessionRepository
    ReminderService --> TaskRepository
    ReminderService --> ReminderRepository
    ProgressService --> TaskRepository
    ProgressService --> SessionRepository
    Database <|.. SQLiteDatabase
    Database <|.. PostgresDatabase
```

The domain records (User/Student, Subject, StudyTask, StudySession, Reminder) from Part A 5.4 are unchanged as database tables (`schema.sql`); the repositories return them as dictionaries.

## Changes from Part A

| Part A design | Final implementation | Reason |
|---|---|---|
| TaskService created reminders as part of saving a task (SD-03) | TaskService notifies observers; ReminderService subscribes (Observer pattern) | TaskService no longer depends on reminder rules; a second reaction to task saves can be added without editing TaskService |
| Reminder scheduler wakes up on a timer (SD-03) | `issue_due` runs at the start of every signed-in request and on every task save | Vercel functions only run when a request arrives. A reminder that fell due while the student was signed out is created at the next sign-in, stamped with the time it became due, which still meets US-07 AC3 |
| No class for routing | `Router` plus one controller per area | Each route maps to one controller method; adding a feature adds a route line instead of editing a long if/elif chain |
| Password hashing inside the user class | Separate `PasswordHasher` | The hashing method can change (NFR-03) without touching sign-in rules |
| Progress totals in the client | `ProgressService` on the server | US-08 rules are tested with pytest and the client only displays them |
| Task state rules only on the server | Server sends the allowed transitions in the dashboard response | The client builds its status menus from the same table, so the rules exist once |
| A deleted subject's soft-deleted tasks were not considered | Subject deletion removes its already-deleted tasks | Found as BUG-05: otherwise a subject whose tasks were all deleted could never be deleted |
| Database chosen later ("open choice", Part A 6.1) | PostgreSQL (Neon) live, SQLite locally and in tests, behind one `Database` interface | Tests run in a fresh database without network access |
| Study timer US-06 | Not built | Removed from scope during Part A planning |

## Changed state machine (SM-01)

Unchanged from Part A: Pending → In Progress or Cancelled; In Progress → Completed or Cancelled; Pending or In Progress → Overdue when the deadline passes; Overdue → In Progress or Cancelled. A revised deadline resets the overdue check and, through ReminderService, gets a new reminder.
