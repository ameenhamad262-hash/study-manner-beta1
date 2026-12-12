"""Study task states and the allowed transitions (state machine SM-01, Part A 5.3)."""

PENDING = "Pending"
IN_PROGRESS = "In Progress"
COMPLETED = "Completed"
CANCELLED = "Cancelled"
OVERDUE = "Overdue"

ALL_STATUSES = (PENDING, IN_PROGRESS, COMPLETED, CANCELLED, OVERDUE)

# Unfinished work: it can still go overdue and can still get a reminder.
UNFINISHED_STATUSES = (PENDING, IN_PROGRESS, OVERDUE)

ALLOWED_TRANSITIONS = {
    PENDING: (IN_PROGRESS, CANCELLED),
    IN_PROGRESS: (COMPLETED, CANCELLED),
    OVERDUE: (IN_PROGRESS, CANCELLED),
    COMPLETED: (),
    CANCELLED: (),
}

TASK_KINDS = ("Assignment", "Exam", "Other")
PRIORITIES = ("Low", "Medium", "High")


def can_change(current, new):
    """Return True if a student may move a task from current to new.

    Keeping the same status is always allowed. Overdue is set only by the
    system when the deadline passes, never by the student.
    """
    return new == current or new in ALLOWED_TRANSITIONS.get(current, ())
