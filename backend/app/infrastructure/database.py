"""SQLite connection helper, schema setup, and demo user seeding (Infrastructure layer)."""

import sqlite3

from app.domain.enums import UserRole


class DatabaseConnection:
    """Manages one SQLite connection configured for multi-threaded web workers."""

    def __init__(self, db_path: str = "urms.db") -> None:
        self.db_path = db_path
        # check_same_thread=False lets sync web worker threads share this connection safely.
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")

    def connect(self) -> sqlite3.Connection:
        """Return the active SQLite connection."""
        return self._conn

    def close(self) -> None:
        """Close the SQLite connection cleanly (useful in tests)."""
        self._conn.close()

    def init_schema(self) -> None:
        """Create the four relational tables if they do not already exist."""
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                role TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS resources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                resource_type TEXT NOT NULL,
                location TEXT NOT NULL,
                capacity INTEGER NOT NULL,
                metadata TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                resource_id INTEGER NOT NULL,
                booking_date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                purpose TEXT NOT NULL,
                status TEXT NOT NULL,
                rejection_reason TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (resource_id) REFERENCES resources (id)
            );

            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                booking_id INTEGER NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (booking_id) REFERENCES bookings (id)
            );
            """
        )
        self._conn.commit()

    def seed_demo_users(self) -> None:
        """Insert the three simulated demo accounts idempotently (real auth is out of scope)."""
        demo_users = [
            ("Sara Khan", "student1@bahria.edu.pk", UserRole.STUDENT.value),
            ("Ali Raza", "student2@bahria.edu.pk", UserRole.STUDENT.value),
            ("Lab-in-Charge Bilal", "admin1@bahria.edu.pk", UserRole.ADMIN.value),
        ]
        self._conn.executemany(
            "INSERT OR IGNORE INTO users (name, email, role) VALUES (?, ?, ?)",
            demo_users,
        )
        self._conn.commit()
