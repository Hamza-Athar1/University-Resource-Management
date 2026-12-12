"""SQLite repository for reading users (Infrastructure layer)."""

import sqlite3

from app.domain.enums import UserRole
from app.domain.user import User
from app.infrastructure.database import DatabaseConnection


class UserRepository:
    """Reads User records from the SQLite users table."""

    def __init__(self, db: DatabaseConnection) -> None:
        self._db = db

    def get_by_id(self, user_id: int) -> User | None:
        row = (
            self._db.connect()
            .execute(
                "SELECT id, name, email, role, password_hash FROM users WHERE id = ?",
                (user_id,),
            )
            .fetchone()
        )
        return self._row_to_user(row) if row else None

    def get_by_email(self, email: str) -> User | None:
        row = (
            self._db.connect()
            .execute(
                "SELECT id, name, email, role, password_hash FROM users WHERE lower(email) = lower(?)",
                (email.strip(),),
            )
            .fetchone()
        )
        return self._row_to_user(row) if row else None

    def list_all(self) -> list[User]:
        rows = (
            self._db.connect()
            .execute("SELECT id, name, email, role, password_hash FROM users ORDER BY id")
            .fetchall()
        )
        return [self._row_to_user(row) for row in rows]

    @staticmethod
    def _row_to_user(row: sqlite3.Row) -> User:
        return User(
            id=row["id"],
            name=row["name"],
            email=row["email"],
            role=UserRole(row["role"]),
            password_hash=row["password_hash"],
        )
