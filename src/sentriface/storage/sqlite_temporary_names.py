"""Issue #122 B1: library-wide authority for automatic "Somebody N" temporary names.

A number is allocated only when an operator confirms a temporary name. The allocation table is
append-only and lives in the encrypted identity database, so it follows backup and restore. A
number is never reused: renaming, archiving, merging, deleting or purging the Person keeps its
allocation, and allocation skips any number already used by a current or historical name.
"""
from __future__ import annotations

import re
import sqlite3

from sentriface.models import utc_now

TEMPORARY_NAME_PREFIX = "Somebody"
TEMPORARY_NAME_PATTERN = re.compile(r"^\s*somebody\s+0*(\d{1,9})\s*$", re.IGNORECASE)
MAX_REQUEST_ID_LENGTH = 80


class TemporaryNameChanged(ValueError):
    """The name the operator confirmed is no longer the one this request would receive."""

    def __init__(self, proposed: dict[str, object]) -> None:
        super().__init__(f"{proposed['name']} is the temporary name now available")
        self.proposed = proposed


def temporary_name(number: int) -> str:
    return f"{TEMPORARY_NAME_PREFIX} {int(number)}"


def temporary_number(name: object) -> int | None:
    match = TEMPORARY_NAME_PATTERN.match(str(name or ""))
    return int(match.group(1)) if match else None


TEMPORARY_NAME_SCHEMA = """
    CREATE TABLE IF NOT EXISTS temporary_name_allocations (
        number INTEGER PRIMARY KEY CHECK(number > 0),
        name TEXT NOT NULL UNIQUE COLLATE NOCASE,
        request_id TEXT NOT NULL UNIQUE,
        source TEXT NOT NULL CHECK(source IN ('BASELINE', 'RESERVATION')),
        created_at TEXT NOT NULL,
        created_by TEXT,
        person_id TEXT,
        bound_at TEXT
    );
    CREATE TRIGGER IF NOT EXISTS temporary_name_allocations_no_delete
    BEFORE DELETE ON temporary_name_allocations
    BEGIN SELECT RAISE(ABORT, 'Temporary name allocations are permanent'); END;
    CREATE TRIGGER IF NOT EXISTS temporary_name_allocations_no_renumber
    BEFORE UPDATE OF number, name, request_id, source, created_at ON temporary_name_allocations
    BEGIN SELECT RAISE(ABORT, 'Temporary name allocations are immutable'); END;
"""


def _used_numbers(conn: sqlite3.Connection, floor: int = 0) -> set[int]:
    """Numbers of every current or historical "Somebody N" name above `floor`."""
    tables = {str(row[0]) for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    # Older and minimal libraries may lack the history tables; only present sources are read.
    sources = [(table, column) for table, column in (
        ("persons", "name"),
        ("person_change_history", "previous_name"),
        ("person_change_history", "new_name"),
        ("photo_review_faces", "new_person_name"),
    ) if table in tables]
    if not sources:
        return set()
    rows = conn.execute(" UNION ALL ".join(
        f"SELECT {column} FROM {table} WHERE {column} LIKE 'somebody %'" for table, column in sources
    )).fetchall()
    numbers = {temporary_number(row[0]) for row in rows}
    return {number for number in numbers if number is not None and number > floor}


def seed_temporary_name_baseline(conn: sqlite3.Connection) -> None:
    """Start after the highest number already present in records and retained history."""
    if conn.execute("SELECT 1 FROM temporary_name_allocations LIMIT 1").fetchone():
        return
    used = _used_numbers(conn)
    if not used:
        return
    highest = max(used)
    conn.execute(
        """INSERT INTO temporary_name_allocations(number, name, request_id, source, created_at)
           VALUES (?, ?, 'baseline:v38', 'BASELINE', ?)""",
        (highest, temporary_name(highest), utc_now()),
    )


def reserved_temporary_name(conn: sqlite3.Connection, request_id: str) -> dict[str, object] | None:
    """The allocation a request already holds, so a reloaded draft shows its confirmed name. Read-only."""
    request = str(request_id or "").strip()
    if not request or len(request) > MAX_REQUEST_ID_LENGTH:
        return None
    row = conn.execute(
        "SELECT number, name FROM temporary_name_allocations WHERE request_id = ? AND source = 'RESERVATION'", (request,),
    ).fetchone()
    return {"number": int(row["number"]), "name": str(row["name"]), "reserved": True} if row else None


def next_temporary_name(conn: sqlite3.Connection) -> dict[str, object]:
    floor = int(conn.execute("SELECT COALESCE(MAX(number), 0) FROM temporary_name_allocations").fetchone()[0])
    used = _used_numbers(conn, floor)
    number = floor + 1
    while number in used:
        number += 1
    return {"number": number, "name": temporary_name(number)}


def reserve_temporary_name(
    conn: sqlite3.Connection, request_id: str, expected_name: str | None, created_by: str | None,
) -> dict[str, object]:
    """Allocate inside the caller's write transaction. A repeated request returns its allocation."""
    request = str(request_id or "").strip()
    if not request or len(request) > MAX_REQUEST_ID_LENGTH:
        raise ValueError("A temporary name request needs a request ID")
    existing = conn.execute(
        "SELECT number, name FROM temporary_name_allocations WHERE request_id = ?", (request,),
    ).fetchone()
    if existing is not None:
        allocation = {"number": int(existing["number"]), "name": str(existing["name"]), "repeated": True}
    else:
        allocation = {**next_temporary_name(conn), "repeated": False}
    if expected_name is not None and str(expected_name).strip().casefold() != str(allocation["name"]).casefold():
        raise TemporaryNameChanged({"number": allocation["number"], "name": allocation["name"]})
    if existing is None:
        conn.execute(
            """INSERT INTO temporary_name_allocations(number, name, request_id, source, created_at, created_by)
               VALUES (?, ?, ?, 'RESERVATION', ?, ?)""",
            (allocation["number"], allocation["name"], request, utc_now(), (created_by or "")[:200] or None),
        )
    return allocation


def bind_temporary_name(conn: sqlite3.Connection, person_id: str, name: str) -> None:
    """Record which Person received a reserved name; the number stays allocated regardless."""
    if temporary_number(name) is None:
        return
    conn.execute(
        """UPDATE temporary_name_allocations SET person_id = ?, bound_at = ?
           WHERE name = ? COLLATE NOCASE AND person_id IS NULL AND source = 'RESERVATION'""",
        (person_id, utc_now(), str(name).strip()),
    )
