"""SQLite repository for bookings and approved time-slot conflict queries."""

import sqlite3
from datetime import date, datetime, time

from app.domain.booking import Booking
from app.domain.booking_state import state_from_status
from app.domain.enums import BookingStatus
from app.infrastructure.database import DatabaseConnection


class BookingRepository:
    """Persists Booking aggregates and checks overlapping APPROVED reservations."""

    def __init__(self, db: DatabaseConnection) -> None:
        self._db = db

    def create(self, booking: Booking) -> Booking:
        conn = self._db.connect()
        created_at = booking.created_at or datetime.now()
        cursor = conn.execute(
            """
            INSERT INTO bookings (
                user_id, resource_id, booking_date, start_time, end_time,
                purpose, status, rejection_reason, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                booking.user_id,
                booking.resource_id,
                booking.booking_date.isoformat(),
                booking.start_time.strftime("%H:%M"),
                booking.end_time.strftime("%H:%M"),
                booking.purpose,
                booking.status.value,
                booking.rejection_reason,
                created_at.isoformat(),
            ),
        )
        conn.commit()
        booking.id = cursor.lastrowid
        booking.created_at = created_at
        return booking

    def get_by_id(self, booking_id: int) -> Booking | None:
        row = (
            self._db.connect()
            .execute("SELECT * FROM bookings WHERE id = ?", (booking_id,))
            .fetchone()
        )
        return self._row_to_booking(row) if row else None

    def list_all(self, status: BookingStatus | None = None) -> list[Booking]:
        conn = self._db.connect()
        if status is None:
            rows = conn.execute("SELECT * FROM bookings ORDER BY id DESC").fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM bookings WHERE status = ? ORDER BY id ASC",
                (status.value,),
            ).fetchall()
        return [self._row_to_booking(row) for row in rows]

    def list_by_user(self, user_id: int) -> list[Booking]:
        rows = (
            self._db.connect()
            .execute("SELECT * FROM bookings WHERE user_id = ? ORDER BY id DESC", (user_id,))
            .fetchall()
        )
        return [self._row_to_booking(row) for row in rows]

    def find_approved_conflicts(
        self,
        resource_id: int,
        booking_date: date,
        start_time: time,
        end_time: time,
        exclude_booking_id: int | None = None,
    ) -> list[Booking]:
        """Return APPROVED bookings overlapping [start_time, end_time).

        Two intervals overlap iff existing.start < new.end AND existing.end > new.start.
        Touching back-to-back slots (09:00-10:00 and 10:00-11:00) do NOT overlap because 10:00 < 10:00 is False.
        """
        query = """
            SELECT * FROM bookings
            WHERE resource_id = ?
              AND booking_date = ?
              AND status = 'APPROVED'
              AND start_time < ?
              AND end_time > ?
        """
        params: list[object] = [
            resource_id,
            booking_date.isoformat(),
            end_time.strftime("%H:%M"),
            start_time.strftime("%H:%M"),
        ]
        if exclude_booking_id is not None:
            query += " AND id != ?"
            params.append(exclude_booking_id)

        rows = self._db.connect().execute(query, params).fetchall()
        return [self._row_to_booking(row) for row in rows]

    def update_status(
        self,
        booking_id: int,
        status: BookingStatus,
        rejection_reason: str | None,
    ) -> None:
        conn = self._db.connect()
        conn.execute(
            "UPDATE bookings SET status = ?, rejection_reason = ? WHERE id = ?",
            (status.value, rejection_reason, booking_id),
        )
        conn.commit()

    @staticmethod
    def _row_to_booking(row: sqlite3.Row) -> Booking:
        return Booking(
            id=row["id"],
            user_id=row["user_id"],
            resource_id=row["resource_id"],
            booking_date=date.fromisoformat(row["booking_date"]),
            start_time=time.fromisoformat(row["start_time"]),
            end_time=time.fromisoformat(row["end_time"]),
            purpose=row["purpose"],
            state=state_from_status(BookingStatus(row["status"])),
            rejection_reason=row["rejection_reason"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )
