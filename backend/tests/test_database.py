"""Tests for SQLite DatabaseConnection, schema creation, and demo user seeding (Task 3.2)."""

import sqlite3
import threading
from pathlib import Path

from app.infrastructure.database import DatabaseConnection


def test_init_schema_creates_all_four_tables(tmp_path: Path) -> None:
    db = DatabaseConnection(str(tmp_path / "test.db"))
    db.init_schema()

    rows = db.connect().execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    ).fetchall()
    table_names = {row["name"] for row in rows}

    assert {"users", "resources", "bookings", "notifications"}.issubset(table_names)
    db.close()


def test_seed_demo_users_is_idempotent_and_seeds_three_users() -> None:
    db = DatabaseConnection(":memory:")
    db.init_schema()
    db.seed_demo_users()
    db.seed_demo_users()  # Calling twice must not create duplicates.

    rows = db.connect().execute("SELECT email, role FROM users ORDER BY id").fetchall()
    users = [(row["email"], row["role"]) for row in rows]

    assert users == [
        ("student1@bahria.edu.pk", "STUDENT"),
        ("student2@bahria.edu.pk", "STUDENT"),
        ("admin1@bahria.edu.pk", "ADMIN"),
        ("faculty1@bahria.edu.pk", "FACULTY"),
    ]
    db.close()


def test_connection_uses_row_factory_and_check_same_thread_false(tmp_path: Path) -> None:
    db = DatabaseConnection(str(tmp_path / "thread_test.db"))
    db.init_schema()
    db.seed_demo_users()

    conn = db.connect()
    assert conn.row_factory is sqlite3.Row

    # FastAPI runs sync routes on a worker threadpool, so another thread must be able to query.
    result: list[int] = []

    def worker() -> None:
        count = db.connect().execute("SELECT COUNT(*) AS cnt FROM users").fetchone()["cnt"]
        result.append(count)

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()

    assert result == [4]
    db.close()
