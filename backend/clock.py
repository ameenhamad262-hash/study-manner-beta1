"""The current time, kept behind one function so tests can replace it with a fixed time."""
from datetime import datetime, timezone


def utc_now():
    """Return the current time in UTC, without microseconds."""
    return datetime.now(timezone.utc).replace(microsecond=0)
