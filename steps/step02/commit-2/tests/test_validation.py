"""Unit tests for backend/validation.py. Owner: Ameen (back-end core)."""
from datetime import timezone

import pytest

from backend.config import MAX_TEXT_LENGTH
from backend.errors import ValidationError
from backend.validation import optional_int, parse_datetime, require_int, require_text, to_iso


@pytest.mark.parametrize("value", ["", "   ", None, "x" * (MAX_TEXT_LENGTH + 1)])
def test_require_text_rejects_empty_and_too_long(value):
    with pytest.raises(ValidationError):
        require_text(value, "Title")


def test_require_text_accepts_the_maximum_length_and_trims():
    assert require_text("  " + "x" * MAX_TEXT_LENGTH + "  ", "Title") == "x" * MAX_TEXT_LENGTH


@pytest.mark.parametrize("value, expected", [("0", 0), (40, 40), ("10080", 10080)])
def test_require_int_accepts_values_on_the_boundaries(value, expected):
    assert require_int(value, "Minutes") == expected


@pytest.mark.parametrize("value", ["-1", "10081", "4.5", "forty", True])
def test_require_int_rejects_values_outside_the_range_or_not_whole(value):
    with pytest.raises(ValidationError):
        require_int(value, "Minutes")


def test_optional_int_treats_blank_as_not_recorded():
    assert optional_int("", "Actual minutes") is None


def test_parse_datetime_converts_to_utc():
    parsed = parse_datetime("2026-12-11T13:00:00+03:00")
    assert parsed.tzinfo == timezone.utc and parsed.hour == 10
    assert to_iso(parsed) == "2026-12-11T10:00:00+00:00"


@pytest.mark.parametrize("value", ["2026-12-11T10:00:00", "next friday", None])
def test_parse_datetime_rejects_missing_time_zone_or_text(value):
    with pytest.raises(ValidationError):
        parse_datetime(value)
