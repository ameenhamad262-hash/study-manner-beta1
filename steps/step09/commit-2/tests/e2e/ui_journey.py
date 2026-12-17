"""End-to-end system test through the browser (one student journey, Part B Task 3).

Run the app first (start.bat or `python api/index.py`), then:
    pip install playwright && playwright install chromium
    python tests/e2e/ui_journey.py http://127.0.0.1:8000/
It signs up, adds a subject and an exam, starts and completes it, plans and
logs a study session, and checks the progress figures. Exits non-zero on failure.
"""
import sys
import uuid
from datetime import datetime, timedelta

from playwright.sync_api import expect, sync_playwright


def local_input(moment):
    return moment.strftime("%Y-%m-%dT%H:%M")


def run(base_url):
    email = f"e2e-{uuid.uuid4().hex[:8]}@example.com"
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.on("dialog", lambda prompt: prompt.accept())
        page.goto(base_url)
        dialog = page.locator("#dialog")

        page.get_by_role("button", name="Create an account").click()
        page.get_by_label("Your name").fill("E2E Student")
        page.get_by_label("Email").fill(email)
        page.get_by_label("Password").fill("password1")
        page.get_by_role("button", name="Create account").click()
        expect(page.locator("#message")).to_contain_text("Account created")
        page.get_by_role("button", name="Sign in").click()
        expect(page.get_by_role("heading", name="Overview")).to_be_visible()

        page.get_by_role("link", name="Subjects").click()
        page.get_by_role("button", name="Add subject").click()
        dialog.get_by_label("Name", exact=True).fill("Mathematics")
        dialog.get_by_role("button", name="Add", exact=True).click()
        expect(page.locator("#view")).to_contain_text("Mathematics")

        page.get_by_role("link", name="Tasks").click()
        page.get_by_role("button", name="Add task").click()
        dialog.get_by_label("Title", exact=True).fill("Maths exam")
        dialog.get_by_label("Subject").select_option(label="Mathematics")
        dialog.get_by_label("Type").select_option("Exam")
        dialog.get_by_label("Deadline", exact=True).fill(local_input(datetime.now() + timedelta(hours=10)))
        dialog.get_by_role("button", name="Add", exact=True).click()
        expect(page.locator("#view")).to_contain_text("Maths exam")
        expect(page.locator("#reminder-count")).to_have_text("1")  # deadline within 24 h: reminder now

        page.get_by_role("button", name="Start", exact=True).click()
        expect(page.locator("#view")).to_contain_text("In Progress")
        page.get_by_role("button", name="Complete", exact=True).click()
        page.locator("[data-filter=completed]").click()
        expect(page.locator("#view")).to_contain_text("Maths exam")

        page.get_by_role("link", name="Schedule").click()
        page.get_by_role("button", name="Plan session").click()
        dialog.get_by_label("What you will study", exact=True).fill("Algebra revision")
        dialog.get_by_label("Subject").select_option(label="Mathematics")
        dialog.get_by_label("Starts", exact=True).fill(local_input(datetime.now() - timedelta(hours=2)))
        dialog.get_by_role("button", name="Add", exact=True).click()
        page.get_by_role("button", name="Log time").click()
        dialog.get_by_label("Minutes actually studied", exact=True).fill("40")
        dialog.get_by_role("button", name="Save", exact=True).click()
        expect(page.locator("#view")).to_contain_text("40 min studied")

        page.get_by_role("link", name="Progress").click()
        figures = page.locator(".figures")
        expect(figures).to_contain_text("Tasks completed1")
        expect(figures).to_contain_text("40 min")

        page.get_by_role("link", name="Reminders").click()
        page.get_by_role("button", name="Mark read").click()
        expect(page.locator("#reminder-count")).to_have_text("")

        page.get_by_role("button", name="Sign out").click()
        expect(page.get_by_role("heading", name="Sign in")).to_be_visible()
        browser.close()
    print("UI journey passed for", email)


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000/")
