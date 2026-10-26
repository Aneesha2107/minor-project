"""Isolated SQL execution sandbox for student assessments.

Security model
--------------
* Every attempt runs against its own **in-memory SQLite database** created from
  the challenge's ``dataset_sql``. This database is completely separate from the
  application database; a student query can never touch production data.
* A SQLite ``set_authorizer`` callback rejects every operation except read-only
  table reads and function calls (no ATTACH/DETACH, no PRAGMA writes, no writes
  of any kind). This is the real security boundary - not keyword blocking.
* Only ``SELECT`` / ``WITH`` statements are accepted.
* A progress handler enforces a wall-clock statement timeout.
* Result sets are capped at ``SQL_MAX_ROWS`` rows.

This is intentionally conservative. Do not weaken it without a stronger
isolation mechanism (e.g. a container/micro-VM).
"""
from __future__ import annotations

import re
import sqlite3
import time
from dataclasses import dataclass

from app.core.config import settings


class QuerySecurityError(ValueError):
    """Raised when a query violates the execution policy."""


class QueryExecutionError(RuntimeError):
    """Raised when a query is rejected by SQLite or times out."""


@dataclass
class QueryResult:
    columns: list[str]
    rows: list[tuple]
    duration_ms: int


_ALLOWED_FIRST = ("select", "with", "explain")

# SQLite authorizer action codes we permit (read-only subset).
try:
    import sqlite3 as _s

    _OK_ACTIONS = {
        _s.SQLITE_SELECT,
        _s.SQLITE_READ,
        _s.SQLITE_FUNCTION,
    }
except AttributeError:  # pragma: no cover
    _OK_ACTIONS = set()

_COMMENT_RE = re.compile(r"(--[^\n]*|/\*.*?\*/)", re.DOTALL)


def _assert_single_statement(query: str) -> None:
    stripped = _COMMENT_RE.sub(" ", query).strip().rstrip(";").strip()
    if not stripped:
        raise QuerySecurityError("The query is empty.")
    # Reject multiple statements (semicolon in the middle).
    if ";" in stripped:
        raise QuerySecurityError("Only a single statement is allowed.")
    first = stripped.split(None, 1)[0].lower()
    if first not in _ALLOWED_FIRST:
        raise QuerySecurityError("Only read-only SELECT (or WITH) queries are allowed.")


def _authorizer(action: int, arg1, arg2, dbname, source):
    if action in _OK_ACTIONS:
        return sqlite3.SQLITE_OK
    # Deny everything else (writes, ATTACH, PRAGMA writes, transactions...).
    return sqlite3.SQLITE_DENY


def run_query(dataset_sql: str, query: str, *, timeout_ms: int | None = None,
              max_rows: int | None = None) -> QueryResult:
    """Execute ``query`` against an isolated in-memory database built from
    ``dataset_sql`` and return the result set."""
    timeout_ms = timeout_ms or settings.sql_statement_timeout_ms
    max_rows = max_rows or settings.sql_max_rows

    _assert_single_statement(query)

    conn = sqlite3.connect(":memory:")
    try:
        # Build the dataset before locking down the connection.
        conn.executescript(dataset_sql)

        conn.set_authorizer(_authorizer)

        deadline = time.monotonic() + (timeout_ms / 1000.0)

        def _progress():
            if time.monotonic() > deadline:
                return 1  # non-zero aborts the query
            return 0

        conn.set_progress_handler(_progress, 2000)

        started = time.monotonic()
        try:
            cursor = conn.execute(query)
            columns = [d[0] for d in cursor.description] if cursor.description else []
            raw_rows = cursor.fetchmany(max_rows)
        except sqlite3.OperationalError as exc:
            if "interrupted" in str(exc).lower() or "progress" in str(exc).lower():
                raise QueryExecutionError("Query exceeded the time limit.") from exc
            raise QueryExecutionError(str(exc)) from exc
        except sqlite3.DatabaseError as exc:
            raise QueryExecutionError(str(exc)) from exc
        duration_ms = int((time.monotonic() - started) * 1000)
        rows = [tuple(row) for row in raw_rows]
        return QueryResult(columns=columns, rows=rows, duration_ms=duration_ms)
    finally:
        conn.set_authorizer(None)
        conn.close()
