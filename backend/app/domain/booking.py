"""Booking domain entity holding BookingState as single source of truth."""

from dataclasses import dataclass, field
from datetime import date, datetime, time

from app.domain.booking_state import BookingState, PendingState
from app.domain.enums import BookingStatus
from app.domain.exceptions import ValidationError

CAMPUS_OPEN = time(8, 0)
CAMPUS_CLOSE = time(18, 0)


@dataclass
class Booking:
    """Represents a reservation request with lifecycle transitions and slot rules."""

    id: int | None
    user_id: int
    resource_id: int
    booking_date: date
    start_time: time
    end_time: time
    purpose: str
    state: BookingState = field(default_factory=PendingState)
    rejection_reason: str | None = None
    created_at: datetime | None = None

    @property
    def status(self) -> BookingStatus:
        """Derived read-only status so state and status can never drift out of sync."""
        return self.state.status

    def validate_time_slot(self) -> None:
        """Enforce campus hours (08:00-18:00), valid order, non-past date, and purpose."""
        if self.booking_date < date.today():
            raise ValidationError("Booking date cannot be in the past.")
        if self.start_time >= self.end_time:
            raise ValidationError("Start time must be earlier than end time.")
        if self.start_time < CAMPUS_OPEN or self.end_time > CAMPUS_CLOSE:
            raise ValidationError("Bookings must fall within campus hours (08:00-18:00).")
        if not self.purpose.strip():
            raise ValidationError("Booking purpose cannot be blank.")

    def overlaps_with(self, start: time, end: time) -> bool:
        """Return True iff [self.start_time, self.end_time) overlaps [start, end).

        Touching back-to-back slots (09:00-10:00 and 10:00-11:00) return False.
        """
        return self.start_time < end and start < self.end_time

    def approve(self) -> None:
        """Delegate approval transition to the current BookingState."""
        self.state.approve(self)

    def reject(self, reason: str | None = None) -> None:
        """Delegate rejection transition to the current BookingState."""
        self.state.reject(self, reason)

    def cancel(self) -> None:
        """Delegate cancellation transition to the current BookingState."""
        self.state.cancel(self)
