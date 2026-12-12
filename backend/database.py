"""Database connections.

Repositories depend on the small Database interface below, not on SQLite or
PostgreSQL directly. The live site uses PostgreSQL on Neon; the local demo and
the tests use SQLite. SQL is written with ? placeholders and the PostgreSQL
adapter translates them.
"""
import sqlite3

from backend.config import DATABASE_URL, LOCAL_DB_PATH, RUNNING_ON_VERCEL, SCHEMA_FILE

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:  # The local demo and the tests run without the PostgreSQL driver.
    psycopg = None

INTEGRITY_ERRORS = (sqlite3.IntegrityError,) + ((psycopg.IntegrityError,) if psycopg else ())


class Database:
    """One connection for one request. Used as a context manager:
    the work is committed if the request succeeds and rolled back if it fails."""

    def execute(self, sql, params=()):
        """Run one statement and return its cursor."""
        raise NotImplementedError

    def fetch_one(self, sql, params=()):
        """Return the first row as a dict, or None."""
        row = self.execute(sql, params).fetchone()
        return dict(row) if row else None

    def fetch_all(self, sql, params=()):
        """Return every row as a list of dicts."""
        return [dict(row) for row in self.execute(sql, params).fetchall()]

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        raise NotImplementedError


class SQLiteDatabase(Database):
    """SQLite connection for the local demo and the tests."""

    def __init__(self, path=LOCAL_DB_PATH):
        self.connection = sqlite3.connect(path, timeout=15)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys=ON")

    def execute(self, sql, params=()):
        return self.connection.execute(sql, params)

    def create_schema(self):
        """Create the tables from schema.sql, using SQLite's column types."""
        schema = SCHEMA_FILE.read_text(encoding="utf8")
        schema = schema.replace("BIGSERIAL PRIMARY KEY", "INTEGER PRIMARY KEY").replace("BIGINT", "INTEGER")
        self.connection.executescript(schema)

    def __exit__(self, exc_type, exc, traceback):
        try:
            if exc_type:
                self.connection.rollback()
            else:
                self.connection.commit()
        finally:
            self.connection.close()


class PostgresDatabase(Database):
    """PostgreSQL connection for the live site (Neon)."""

    CONNECT_TIMEOUT_SECONDS = 10

    def __init__(self, url=DATABASE_URL):
        if psycopg is None:
            raise RuntimeError("The PostgreSQL driver (psycopg) is not installed.")
        # prepare_threshold=None: Neon's pooled connections do not keep prepared statements.
        self.connection = psycopg.connect(
            url, row_factory=dict_row, connect_timeout=self.CONNECT_TIMEOUT_SECONDS, prepare_threshold=None
        )

    def execute(self, sql, params=()):
        return self.connection.execute(sql.replace("?", "%s"), params)

    def __exit__(self, exc_type, exc, traceback):
        try:
            if exc_type:
                self.connection.rollback()
            else:
                self.connection.commit()
        finally:
            self.connection.close()


def connect():
    """Open the database for this environment: Neon when DATABASE_URL is set, otherwise SQLite."""
    if DATABASE_URL:
        return PostgresDatabase()
    if RUNNING_ON_VERCEL:
        raise RuntimeError("DATABASE_URL is not configured.")
    return SQLiteDatabase()


def create_local_schema():
    """Create the SQLite tables for the local demo."""
    with SQLiteDatabase() as db:
        db.create_schema()
