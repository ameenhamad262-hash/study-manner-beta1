## What it does

## User story / defect
<!-- e.g. US-04. For a bug fix write: Fixes #<issue number> -->

## Design principle or pattern used
<!-- e.g. SRP: storage moved out of TaskService into TaskRepository. Or "none". -->

## How I tested it
<!-- Which tests you added or ran. Paste the last line of `python -m pytest`. -->

## Checklist (CSE301 inspection checklist, Week 9)
- [ ] Every variable has a value before use; constants are named
- [ ] Conditions and loops are correct (< or <=); every if/elif that needs an else has one
- [ ] Unexpected input (empty field, wrong type) is handled
- [ ] No mutable default arguments; files opened with `with`
- [ ] No bare `except: pass`; errors reach the student as a message
- [ ] One job per class; depends on abstractions; Observer used correctly
- [ ] Clear names, docstrings, no debug prints or commented-out code
- [ ] `python -m pytest` and `python -m flake8` pass
