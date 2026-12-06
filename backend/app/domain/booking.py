"""Booking plain data model (State pattern and time-slot rules added in Task 4.2)."""

from dataclasses import dataclass
from datetime import date, datetime, time

from app.domain.enums import BookingStatus


@dataclass
class Booking:
    """Represents a reservation request for a university resource on a date and time window."""

    id: int | None
    user_id: int
    resource_id: int
    booking_date: date
    start_time: time
    end_time: time
    purpose: str
    status: BookingStatus = BookingStatus.PENDING
    rejection_reason: str | None = None
    created_at: datetime | None = None
