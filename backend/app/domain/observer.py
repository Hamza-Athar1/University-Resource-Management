"""Observer data models (BookingObserver and BookingEventSubject added in Task 4.3)."""

from dataclasses import dataclass
from datetime import datetime

from app.domain.enums import BookingStatus


@dataclass
class Notification:
    """In-app notification stored for a booking owner after an Admin action."""

    id: int | None
    user_id: int
    booking_id: int
    message: str
    created_at: datetime | None = None


@dataclass
class BookingEvent:
    """Immutable event payload broadcast when a booking changes state."""

    booking_id: int
    target_user_id: int
    status: BookingStatus
    message: str
