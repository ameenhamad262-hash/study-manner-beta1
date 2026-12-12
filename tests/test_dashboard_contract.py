"""Checks that the dashboard response has what the front-end reads. Owner: Shnyan.

This is Shnyan's test on a teammate's module (Rawaz's DashboardController and
ProgressService): if a field the views use is renamed on the server, this fails
before the page breaks.
"""
import pytest

from backend.models import task_status

FIELDS_USED_BY_VIEWS = {
    "user": {"id", "name", "email"},
    "progress": {"completed_tasks", "recorded_sessions", "minutes_studied"},
    "rules": {"transitions", "kinds", "priorities"},
}


@pytest.mark.parametrize("section, fields", FIELDS_USED_BY_VIEWS.items())
def test_dashboard_sections_have_the_fields_the_views_read(api, section, fields):
    api.sign_up_and_in()
    state = api.call("GET", "state")[1]
    assert fields <= set(state[section])


def test_dashboard_lists_are_empty_for_a_new_account(api):
    api.sign_up_and_in()
    state = api.call("GET", "state")[1]
    for name in ("subjects", "tasks", "sessions", "reminders"):
        assert state[name] == []


def test_client_transition_rules_match_the_server_state_machine(api):
    api.sign_up_and_in()
    transitions = api.call("GET", "state")[1]["rules"]["transitions"]
    assert transitions == {status: list(targets) for status, targets in task_status.ALLOWED_TRANSITIONS.items()}
