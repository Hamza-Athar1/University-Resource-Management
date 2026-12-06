"""State pattern (Behavioral) governing the Booking lifecycle.

Each concrete BookingState permits only legal transitions and raises
InvalidStateTransitionError (HTTP 409) for illegal actions.
"""

from __future__ import annotations

from abc import ABC
from typing import TYPE_CHECKING

from app.domain.enums import BookingStatus
from app.domain.exceptions import InvalidStateTransitionError

if TYPE_CHECKING:
    from app.domain.booking import Booking


class BookingState(ABC):
    """Base state: rejects every transition unless a subclass explicitly allows it."""

    status: BookingStatus

    def approve(self, booking: Booking) -> None:
        raise InvalidStateTransitionError(f"Cannot approve a {self.status.value} booking.")

    def reject(self, booking: Booking, reason: str | None) -> None:
        raise InvalidStateTransitionError(f"Cannot reject a {self.status.value} booking.")

    def cancel(self, booking: Booking) -> None:
        raise InvalidStateTransitionError(f"Cannot cancel a {self.status.value} booking.")


class PendingState(BookingState):
    """Initial state: can transition to Approved, Rejected, or Cancelled."""

    status = BookingStatus.PENDING

    def approve(self, booking: Booking) -> None:
        booking.state = ApprovedState()

    def reject(self, booking: Booking, reason: str | None) -> None:
        booking.rejection_reason = reason.strip() if reason else None
        booking.state = RejectedState()

    def cancel(self, booking: Booking) -> None:
        booking.state = CancelledState()


class ApprovedState(BookingState):
    """Approved reservation: may still be Cancelled, cannot be approved or rejected again."""

    status = BookingStatus.APPROVED

    def cancel(self, booking: Booking) -> None:
        booking.state = CancelledState()


class RejectedState(BookingState):
    """Terminal state: no further transitions are permitted."""

    status = BookingStatus.REJECTED


class CancelledState(BookingState):
    """Terminal state: no further transitions are permitted."""

    status = BookingStatus.CANCELLED


def state_from_status(status: BookingStatus) -> BookingState:
    """Rebuild the concrete BookingState object when hydrating a Booking from SQLite."""
    mapping: dict[BookingStatus, type[BookingState]] = {
        BookingStatus.PENDING: PendingState,
        BookingStatus.APPROVED: ApprovedState,
        BookingStatus.REJECTED: RejectedState,
        BookingStatus.CANCELLED: CancelledState,
    }
    return mapping[status]()
