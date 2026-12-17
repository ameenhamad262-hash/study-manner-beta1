"""Application settings and named constants.

Every limit the study rules use is named here, so the code has no magic numbers
and a rule such as the 24-hour reminder lead time is changed in one place.
"""
import os
from datetime import timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PUBLIC_DIR = ROOT_DIR / "public"
SCHEMA_FILE = ROOT_DIR / "schema.sql"

DATABASE_URL = os.getenv("DATABASE_URL", "")
LOCAL_DB_PATH = Path(os.getenv("STUDY_DB", str(ROOT_DIR / "study_manner.db")))
RUNNING_ON_VERCEL = bool(os.getenv("VERCEL"))
SECURE_COOKIES = RUNNING_ON_VERCEL or os.getenv("STUDY_SECURE_COOKIE") == "1"

# US-07: a reminder becomes available this long before the deadline.
REMINDER_LEAD_TIME = timedelta(hours=24)

# Accounts and sign-in (US-01, US-02, NFR-03).
SESSION_LIFETIME = timedelta(days=7)
SESSION_COOKIE_NAME = "session"
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128
PASSWORD_HASH_ITERATIONS = 310_000
SALT_BYTES = 16
TOKEN_BYTES = 32

# Input limits.
MAX_TEXT_LENGTH = 160
MAX_MINUTES = 7 * 24 * 60
MAX_REQUEST_BYTES = 20_000
MAX_RECORD_ID = 2_147_483_647

LOCAL_HOST = "127.0.0.1"
LOCAL_PORT = 8000
