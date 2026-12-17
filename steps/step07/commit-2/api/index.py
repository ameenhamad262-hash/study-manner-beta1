"""Study Manner API entry point.

Vercel runs this file as a Python serverless function and uses the `handler`
class. Running it directly starts the local demo at http://127.0.0.1:8000
with an SQLite database.
"""
import sys
from http.server import ThreadingHTTPServer
from pathlib import Path

# Let Vercel and `python api/index.py` find the backend package one folder up.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.config import DATABASE_URL, LOCAL_HOST, LOCAL_PORT  # noqa: E402
from backend.database import create_local_schema  # noqa: E402
from backend.web import StudyMannerHandler  # noqa: E402


class handler(StudyMannerHandler):  # noqa: N801 - Vercel looks for a top-level class named `handler`.
    """The request handler Vercel runs for /api/index."""


if __name__ == "__main__":
    if not DATABASE_URL:
        create_local_schema()
    print(f"Study Manner running at http://{LOCAL_HOST}:{LOCAL_PORT}", flush=True)
    ThreadingHTTPServer((LOCAL_HOST, LOCAL_PORT), handler).serve_forever()
