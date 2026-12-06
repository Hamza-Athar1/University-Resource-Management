"""Observer pattern abstractions (Behavioral) in the pure domain layer.

Only the event payload, observer interface, and subject live here so domain/
stays free of SQLite or framework imports.
"""

from abc import ABC, abstractmethod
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
    """Event payload broadcast when a booking changes state."""

    booking_id: int
    target_user_id: int
    status: BookingStatus
    message: str
    actor_user_id: int | None = None


class BookingObserver(ABC):
    """Subscriber interface implemented by concrete notification handlers."""

    @abstractmethod
    def update(self, event: BookingEvent) -> None:
        """Handle a booking lifecycle event."""


class BookingEventSubject:
    """Publisher that broadcasts BookingEvent updates to attached observers."""

    def __init__(self) -> None:
        self._observers: list[BookingObserver] = []

    def attach(self, observer: BookingObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: BookingObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event: BookingEvent) -> None:
        for observer in list(self._observers):
            observer.update(event)
