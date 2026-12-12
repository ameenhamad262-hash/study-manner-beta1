# Study Manner

CSE301 Software Engineering and Development – team project, University of Kurdistan Hewlêr.

Study Manner keeps a student's coursework and exam deadlines, planned study sessions and the time they actually studied in one place. A student signs in, groups work by subject, gets an in-app reminder 24 hours before a deadline, logs the minutes they really studied, and sees a progress summary.

Live site: https://study-manner-beta1.vercel.app/

## Team

| Member | Scrum role |
|---|---|
| Alaa Aree | Scrum Master |
| Ameen Yousuf | Back-end development |
| Ahmed Karwan | Back-end development |
| Rawaz Redar | Testing and QA |
| Shnyan Saadi | Front-end and UX |

The supervisor acts as Product Owner.

## What it does

| Story | Feature |
|---|---|
| US-01, US-02 | Register, sign in and out; each student sees only their own work |
| US-03 | Subjects to group work by course |
| US-04 | Assignments and exams with a deadline, priority and status (Pending → In Progress → Completed, or Cancelled; Overdue when the deadline passes) |
| US-05 | Plan study sessions and record the minutes actually studied |
| US-07 | One in-app reminder 24 hours before a deadline, waiting at the next sign-in if the student was signed out |
| US-08 | Progress: completed tasks, recorded sessions, minutes studied, time per subject |

## Architecture

Client–server, as chosen in Part A (Task 6). The folders mirror the layers:

```
public/                  Client: HTML, CSS and JavaScript modules
  js/api.js              Every request to the server
  js/format.js           Pure helpers (dates, durations, grouping)
  js/views/              HTML for each page and form
  js/main.js             Navigation, dialog and click handling
api/index.py             Server entry point (Vercel function, or local server)
backend/
  web.py                 HTTP layer: request parsing, cookies, static files
  router.py              Maps each route to a controller method
  app.py                 Composition root: builds repositories, services and controllers
  controllers/           Request handling (AuthController, TaskController, ...)
  services/              Study rules (TaskService, ReminderService, ProgressService, ...)
  repositories/          Data access: the only code that writes SQL
  models/task_status.py  Task states and allowed transitions (SM-01)
  database.py            PostgreSQL (Neon) on the live site, SQLite locally and in tests
schema.sql               Database tables
tests/                   pytest unit and system tests, JavaScript tests, browser journey
docs/                    Class diagram, design changes, test cases, defects
```

## Run it locally

You need Python 3.10 or newer. No other packages are needed for the local demo.

```
python api/index.py
```

Then open http://127.0.0.1:8000. On Windows you can double-click `start.bat`. Without `DATABASE_URL` the app creates a local SQLite file, `study_manner.db`.

## Run the tests

```
pip install -r requirements-dev.txt
python -m pytest                    # Python unit and system tests
node --test tests/js/*.test.mjs     # front-end unit tests (Node 18+)
python -m flake8                    # PEP 8 style check
```

The browser journey test (`tests/e2e/ui_journey.py`) needs Playwright and a running server; instructions are at the top of the file.

## Deploy (Vercel + Neon)

1. In Neon, create a PostgreSQL project and run `schema.sql` once in its SQL Editor.
2. In Vercel, import this repository (framework preset: Other) and add the environment variable `DATABASE_URL` with Neon's **pooled** connection string. Never commit it.
3. Every push to `main` deploys to production; every other branch gets a preview URL.

## Known limits

- Vercel functions only run when a request arrives, so there is no background scheduler. Reminders are checked on every signed-in request; a reminder that fell due while the student was signed out is created at their next sign-in, stamped with the time it became due.
- No password reset, email or push notifications, or rate limiting. Use test data.

## Team rules

See [CODING_STANDARD.md](CODING_STANDARD.md) for the code and Git standards, and `.github/` for the pull request and defect templates.
