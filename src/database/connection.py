"""Database connection (BE-025): MySQL for the project, SQLite for tests and quick local tries.

``connect()`` is a context manager that gives a small ``Database`` object. The transaction is
committed when the block ends normally and rolled back when it fails, and the connection is
always closed. Every driver problem becomes a ``ServiceError`` with a short, friendly message;
SQL text, host names and passwords never reach the user.

All SQL in this project is written with ``%s`` placeholders and values passed separately
(parameterized queries, never string formatting); the SQLite wrapper turns ``%s`` into ``?``.

Heavy or optional libraries (PyMySQL) are imported inside the functions, so importing this module
needs nothing installed. No Streamlit code. Credentials come only from ``config.settings`` (.env).
"""

from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Sequence

from config import settings
from src.schemas import ERR_DB_UNAVAILABLE, ERR_FEATURE_UNAVAILABLE, ServiceError

SCHEMA_FILE = Path(__file__).with_name("schema.sql")

_lock = threading.Lock()
_ready: set[str] = set()  # targets whose tables were already checked in this process


class Database:
    """A thin wrapper so the rest of the code does not care which backend runs."""

    def __init__(self, raw, backend: str) -> None:
        self._raw = raw
        self.backend = backend

    def _sql(self, sql: str) -> str:
        return sql.replace("%s", "?") if self.backend == "sqlite" else sql

    def execute(self, sql: str, params: Sequence = ()) -> int:
        """Run one statement; returns the number of rows it changed."""
        cursor = self._raw.cursor()
        try:
            cursor.execute(self._sql(sql), tuple(params))
            return max(cursor.rowcount, 0)
        finally:
            cursor.close()

    def fetchall(self, sql: str, params: Sequence = ()) -> list[tuple]:
        cursor = self._raw.cursor()
        try:
            cursor.execute(self._sql(sql), tuple(params))
            return [tuple(row) for row in cursor.fetchall()]
        finally:
            cursor.close()

    def commit(self) -> None:
        self._raw.commit()

    def rollback(self) -> None:
        self._raw.rollback()

    def close(self) -> None:
        self._raw.close()


def schema_statements(text: str | None = None) -> list[str]:
    """The statements of schema.sql, without comments."""
    text = SCHEMA_FILE.read_text(encoding="utf-8") if text is None else text
    lines = [line for line in text.splitlines() if not line.strip().startswith("--")]
    return [statement.strip() for statement in "\n".join(lines).split(";") if statement.strip()]


def _target_key() -> str:
    if settings.DB_BACKEND == "sqlite":
        return f"sqlite:{settings.SQLITE_PATH}"
    return f"mysql:{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"


def _driver_errors() -> tuple:
    errors: tuple = (sqlite3.Error, OSError)
    try:
        import pymysql

        errors += (pymysql.MySQLError,)
    except ImportError:
        pass
    return errors


def _open_raw():
    backend = settings.DB_BACKEND
    if backend == "sqlite":
        path = Path(settings.SQLITE_PATH)
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = sqlite3.connect(str(path), timeout=settings.DB_CONNECT_TIMEOUT)
        raw.execute("PRAGMA foreign_keys = ON")
        return raw, "sqlite"
    if backend != "mysql":
        raise ServiceError(ERR_FEATURE_UNAVAILABLE)
    try:
        import pymysql  # optional library: only needed when the real database is on
    except ImportError as exc:
        raise ServiceError(ERR_FEATURE_UNAVAILABLE) from exc
    if not settings.DB_USER:
        raise ServiceError(ERR_DB_UNAVAILABLE)
    raw = pymysql.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        database=settings.DB_NAME,
        connect_timeout=settings.DB_CONNECT_TIMEOUT,
        charset="utf8mb4",
        autocommit=False,
    )
    return raw, "mysql"


def _ensure_schema(db: Database) -> None:
    key = _target_key()
    with _lock:
        if key in _ready:
            return
        for statement in schema_statements():
            db.execute(statement)
        db.commit()
        _ready.add(key)


@contextmanager
def connect() -> Iterator[Database]:
    """Open a connection, make sure the tables exist, and wrap the work in one transaction."""
    errors = _driver_errors()
    db: Database | None = None
    try:
        raw, backend = _open_raw()
        db = Database(raw, backend)
        _ensure_schema(db)
        yield db
        db.commit()
    except ServiceError:
        if db is not None:
            _safe(db.rollback)
        raise
    except errors as exc:
        if db is not None:
            _safe(db.rollback)
        raise ServiceError(ERR_DB_UNAVAILABLE) from exc
    except BaseException:
        if db is not None:
            _safe(db.rollback)
        raise
    finally:
        if db is not None:
            _safe(db.close)


def _safe(action) -> None:
    try:
        action()
    except Exception:  # closing or rolling back a broken connection must not hide the real error
        pass


def reset_ready_cache() -> None:
    """Forget which databases were checked (used by tests that switch to a new file)."""
    with _lock:
        _ready.clear()
