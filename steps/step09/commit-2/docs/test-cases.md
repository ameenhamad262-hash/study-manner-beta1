# Black-box test cases (Part B, Template C)

Each case traces to a user story and names the technique. Expected results were written before the tests ran. Every case except BB-23 is automated; the "Automated in" column names the test that runs it, so `python -m pytest` repeats the whole table.

## Partitions and boundaries chosen

| Input | Valid partitions | Invalid partitions | Boundaries tested |
|---|---|---|---|
| Password length (US-01) | 8–128 characters | 0–7; more than 128 | 7 (below), 8 (on), 9 (above) |
| Email (US-01) | text@domain.tld | no @; nothing before @; no dot in domain; spaces | – |
| Subjects per account (US-03) | 1–10 required | – | 10 (the required minimum) |
| Tasks per account (US-04) | 1–100 required | – | 100 |
| Task subject (US-04) | a subject in my account | another student's subject; a missing ID | – |
| Actual minutes (US-05) | 0–10080 (one week), or empty | negative; above 10080; not a whole number | -1, 0, 10080, 10081 |
| Reminder lead time (US-07) | deadline more than 24 h away | deadline less than 24 h away (reminder at once); already past (no reminder) | 24 h before the deadline |
| Deadline window on the overview (UI) | within 7 days | – | exactly 7 days; 7 days + 1 h |

## Test cases

| Test ID | User story | Criterion | Technique | Input / steps | Expected result | Actual result | Pass / Fail | Designed by | Automated in |
|---|---|---|---|---|---|---|---|---|---|
| BB-01 | US-01 Register | AC1: unused email creates one account | Equivalence partition: valid | Name Sara, email sara@example.com, password password1; Register | Account created (201) | Account created (201) | Pass | Alaa | test_system::test_bb01 |
| BB-02 | US-01 Register | AC2: duplicate email rejected, first account unchanged | Guideline: doing it twice | Register sara@example.com twice with different names | Second attempt: "An account with that email already exists."; first account keeps name Sara | As expected | Pass | Alaa | test_system::test_bb02, test_auth_service::test_register_twice… |
| BB-03 | US-01 Register | Password at least 8 characters | Boundary value: 7, below lower | Password aaaaaaa | Error: "Password must be between 8 and 128 characters." | As expected | Pass | Alaa | test_auth_service::test_password_length_boundary[7] |
| BB-04 | US-01 Register | Password at least 8 characters | Boundary value: 8, on lower | Password aaaaaaaa | Account created | Account created | Pass | Alaa | test_auth_service::test_password_length_boundary[8] |
| BB-05 | US-01 Register | Email must be valid | Equivalence partition: invalid | Email student.uni | Error: "Enter a valid email address." | As expected | Pass | Alaa | test_auth_service::test_require_email_rejects_invalid_addresses |
| BB-06 | US-02 Sign in | AC1: invalid details leave dashboard closed | Equivalence partition: invalid | Correct email, wrong password | 401 "Invalid email or password."; dashboard request returns 401 | As expected | Pass | Alaa | test_system::test_bb06 |
| BB-07 | US-02 Sign in | AC2–3: own exam and session shown; not to another account | Guideline: two accounts | Sara adds an exam and a session; Ali signs in | Sara sees 1 task and 1 session; Ali sees none | As expected | Pass | Alaa | test_system::test_bb07 |
| BB-08 | US-03 Subjects | AC1: at least 10 subjects | Boundary value: 10 | Add 10 subjects | All 10 listed | All 10 listed | Pass | Ahmed | test_task_service::test_account_holds_ten_subjects |
| BB-09 | US-03 Subjects | No duplicate subject names | Guideline: doing it twice | Add Mathematics twice | Error: "That subject already exists." | As expected | Pass | Ahmed | test_task_service::test_duplicate_subject_name_is_rejected |
| BB-10 | US-04 Tasks | AC2: empty title saves nothing | Guideline: empty input | Title empty, valid subject and deadline | Error naming Title; no task saved | As expected | Pass | Ahmed | test_system::test_bb10 |
| BB-11 | US-04 Tasks | AC2: subject outside my account | Equivalence partition: invalid | Ali creates a task with Sara's subject ID | Error: "Choose one of your own subjects." | As expected | Pass | Ahmed | test_system::test_bb11 |
| BB-12 | US-04 Tasks | AC1: account supports 100 tasks | Boundary value: 100 | Add 100 tasks | All 100 listed | All 100 listed | Pass | Ahmed | test_task_service::test_account_holds_one_hundred_tasks |
| BB-13 | US-05 Sessions | Actual minutes 0–10080 | Boundary value: -1, 0, 10080, 10081 | Record each value | -1 and 10081 rejected and previous value kept; 0 and 10080 saved | As expected | Pass | Ameen | test_schedule_and_reminders::test_invalid_actual_minutes…, test_validation::test_require_int… |
| BB-14 | US-05 Sessions | AC2: saved value shown when reopened | Guideline: doing it twice | Record 40 minutes twice on one session | One session, 40 minutes | As expected | Pass | Ameen | test_schedule_and_reminders::test_recording_minutes_twice… |
| BB-15 | US-07 Reminders | AC1: saved ≥24 h ahead → reminder 24 h before | Boundary value: above 24 h | Friday 10:00 exam saved Monday 09:00 | No reminder Monday; one at Thursday 10:00 | As expected | Pass | Ameen | test_schedule_and_reminders::test_exam_entered_monday… |
| BB-16 | US-07 Reminders | AC2: saved <24 h ahead → reminder at once | Boundary value: below 24 h | Friday 10:00 exam saved Thursday 18:00 | One reminder immediately | As expected | Pass | Ameen | test_schedule_and_reminders::test_late_entered_exam… |
| BB-17 | US-07 Reminders | AC3: reopening does not duplicate | Guideline: doing it three times | Open the dashboard 3 times inside the 24 h window | Exactly one reminder | As expected | Pass | Rawaz | test_system::test_bb17 |
| BB-18 | US-07 Reminders | AC3: visible at next sign-in if signed out | Guideline: missed trigger | Student first opens the app 3 h after the exam | One reminder, stamped Thursday 10:00 | As expected (failed before BUG-01 fix) | Pass | Ameen | test_schedule_and_reminders::test_signed_out_student… |
| BB-19 | US-08 Progress | AC2: 40 + 25 = 65; unrecorded adds nothing | Equivalence partition: recorded / not recorded | Sessions with 40, 25 and empty | 65 minutes studied | 65 | Pass | Rawaz | test_system::test_bb19 |
| BB-20 | US-08 Progress | Empty summary | Guideline: empty input | New account | 0 tasks, 0 sessions, 0 minutes | As expected | Pass | Rawaz | test_progress_service::test_empty_account… |
| BB-21 | NFR-01 | Dashboard within 3 s with 10 subjects and 100 tasks | Boundary value: target load | Load the dashboard 10 times | Every load under 3 s | Every load under 0.1 s (local SQLite) | Pass | Rawaz | test_system::test_bb21_nfr01 |
| BB-22 | US-04 (UI) | Task titles shown as text | Guideline: special characters | Title `<b>Essay</b>` | Shown literally, not as bold markup | As expected | Pass | Shnyan | tests/js/format.test.mjs "taskRow escapes the title" |
| BB-23 | NFR-04 (UI) | Every page reachable on a phone | Guideline: smallest screen | Open the app at 390 × 844 and tap each of the 6 pages | All 6 pages reachable without sideways scrolling | As expected (failed before BUG-07 fix) | Pass | Shnyan | Manual, screenshots in the report |

NFR-01 was measured against local SQLite; the live site uses Neon, where the first request after a quiet period is slower while the database wakes up.
