# Study Manner – Coding Standard

Agreed by the team in P6 (Week 8). The people who follow the standard chose it.

## Python: PEP 8

We follow [PEP 8](https://peps.python.org/pep-0008/), checked with `flake8` (settings in `.flake8`).
One agreed difference: lines may be up to 120 characters, because SQL strings are hard to read when split at 79.

- Classes are nouns (`TaskService`, `ReminderRepository`); functions and methods are verbs (`validate_and_create_task`, `issue_due`).
- Constants are UPPER_CASE and live in `backend/config.py` or next to the rule that uses them (`REMINDER_LEAD_TIME`, `MIN_PLANNED_MINUTES`). No magic numbers.
- Every module, class and public function has a docstring. Comments explain *why*, not *what*.
- One job per class and per function. Controllers handle requests, services hold the study rules, repositories are the only code that writes SQL.
- No `if` nested more than 2 levels. Return early instead.
- No mutable default arguments (`def f(x=[])`). Open files with `with`.
- No bare `except:` and no `except: pass`. Expected problems raise an `AppError` subclass with a message the student can act on.
- Every database read and write is filtered by the signed-in student's ID (risk R-04).
- No debug `print`, no commented-out code, no passwords or connection strings in code.

## JavaScript: Airbnb JavaScript Style Guide (subset)

The front-end follows the [Airbnb JavaScript Style Guide](https://github.com/airbnb/javascript) where it applies to plain browser modules:

- ES modules (`import`/`export`), one job per module: `api.js` talks to the server, `format.js` holds pure helpers, `views/` builds HTML, `main.js` wires events.
- `const` by default, `let` only when reassigned, never `var`. 2-space indentation, semicolons, single quotes.
- Any text from the server goes through `escapeHtml` before it is put into HTML.

## Git (process standard)

- Never commit directly to `main`. `main` must always run.
- One branch per change: `feature/<short-name>`, `fix/<short-name>` or `docs/<short-name>`.
- Commit messages start with a verb: Add, Fix, Update, Move, Remove. Commit in small working steps.
- Merge into `main` only through a pull request that one other member has reviewed with the CSE301 inspection checklist and at least one real comment.
- A pull request that fixes a defect says `Fixes #<issue number>`.
- Before opening a PR: `python -m pytest`, `node --test tests/js/*.test.mjs` and `python -m flake8` all pass.
- Review comments name the line, name the problem and suggest a fix. Comment on the code, never on the person.
