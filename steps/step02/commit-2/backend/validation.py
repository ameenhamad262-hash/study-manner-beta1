"""Checks for values that arrive from the client.

Each function returns a clean value or raises ValidationError with a message the
student can act on. Services call these instead of repeating the checks.
"""
import re
from datetime import datetime, timezone

from backend.config import MAX_MINUTES, MAX_RECORD_ID, MAX_TEXT_LENGTH
from backend.errors import ValidationError

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def require_text(value, field):
    """Return the trimmed text, or raise if it is empty or too long."""
    text = str(value or "").strip()
    if not text or len(text) > MAX_TEXT_LENGTH:
        raise ValidationError(f"{field} is required and must be at most {MAX_TEXT_LENGTH} characters.")
    return text


def require_int(value, field, minimum=0, maximum=MAX_MINUTES):
    """Return a whole number between minimum and maximum, or raise."""
    # bool is a subclass of int, so True would otherwise be accepted as 1.
    if isinstance(value, bool) or not str(value).strip().isdigit():
        raise ValidationError(f"{field} must be a whole number.")
    number = int(str(value).strip())
    if not minimum <= number <= maximum:
        raise ValidationError(f"{field} must be between {minimum} and {maximum}.")
    return number


def require_id(value, field="ID"):
    """Return a positive record ID, or raise."""
    return require_int(value, field, 1, MAX_RECORD_ID)


def optional_int(value, field, minimum=0, maximum=MAX_MINUTES):
    """Return None for an empty value, otherwise the checked whole number."""
    if value in ("", None):
        return None
    return require_int(value, field, minimum, maximum)


def require_choice(value, field, choices):
    """Return the value if it is one of the allowed choices, or raise."""
    if value not in choices:
        raise ValidationError(f"{field} must be one of: {', '.join(choices)}.")
    return value


def require_email(value):
    """Return the lower-case email address, or raise if it is not a valid address."""
    email = require_text(value, "Email").lower()
    if not EMAIL_PATTERN.match(email):
        raise ValidationError("Enter a valid email address.")
    return email


def parse_datetime(value, field="Date and time"):
    """Return an aware UTC datetime from an ISO 8601 string that includes a time zone."""
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        raise ValidationError(f"Enter a valid {field.lower()}.") from None
    if parsed.tzinfo is None:
        raise ValidationError(f"Enter a valid {field.lower()}.")
    return parsed.astimezone(timezone.utc).replace(microsecond=0)


def to_iso(moment):
    """Return the storage form of a datetime: ISO 8601 in UTC, to the second."""
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds")


def from_iso(text):
    """Read a datetime that was stored with to_iso."""
    return datetime.fromisoformat(text)
