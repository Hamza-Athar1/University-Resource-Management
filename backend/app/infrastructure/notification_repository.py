"""SQLite repository for plain chronological requester notifications."""

import sqlite3
from datetime import datetime

from app.domain.observer import Notification
from app.infrastructure.database import DatabaseConnection


class NotificationRepository:
    """Stores and retrieves in-app notifications for booking owners."""

    def __init__(self, db: DatabaseConnection) -> None:
        self._db = db

    def create(self, user_id: int, booking_id: int, message: str) -> Notification:
        conn = self._db.connect()
        created_at = datetime.now()
        cursor = conn.execute(
            """
            INSERT INTO notifications (user_id, booking_id, message, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, booking_id, message, created_at.isoformat()),
        )
        conn.commit()
        return Notification(
            id=cursor.lastrowid,
            user_id=user_id,
            booking_id=booking_id,
            message=message,
            created_at=created_at,
        )

    def list_by_user(self, user_id: int) -> list[Notification]:
        rows = (
            self._db.connect()
            .execute(
                "SELECT id, user_id, booking_id, message, created_at FROM notifications WHERE user_id = ? ORDER BY id DESC",
                (user_id,),
            )
            .fetchall()
        )
        return [self._row_to_notification(row) for row in rows]

    @staticmethod
    def _row_to_notification(row: sqlite3.Row) -> Notification:
        return Notification(
            id=row["id"],
            user_id=row["user_id"],
            booking_id=row["booking_id"],
            message=row["message"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )
