"""Strategy pattern (Behavioral) for ordering pending bookings in the Admin queue."""

from abc import ABC, abstractmethod

from app.domain.booking import Booking
from app.domain.enums import UserRole
from app.domain.user import User


class PriorityStrategy(ABC):
    """Abstract Strategy defining how pending bookings are ordered for Admin review."""

    @abstractmethod
    def sort_pending(
        self,
        bookings: list[Booking],
        users_by_id: dict[int, User],
    ) -> list[Booking]:
        """Return bookings ordered according to this strategy."""


class FacultyFirstPriorityStrategy(PriorityStrategy):
    """Ranks Faculty (and Admin) requests ahead of Student requests, then earliest ID."""

    def sort_pending(
        self,
        bookings: list[Booking],
        users_by_id: dict[int, User],
    ) -> list[Booking]:
        def sort_key(booking: Booking) -> tuple[int, int]:
            user = users_by_id.get(booking.user_id)
            rank = 0 if user and user.role in (UserRole.FACULTY, UserRole.ADMIN) else 1
            return (rank, booking.id or 0)

        return sorted(bookings, key=sort_key)


class FirstComeFirstServedStrategy(PriorityStrategy):
    """Orders pending requests strictly by earliest booking ID regardless of role."""

    def sort_pending(
        self,
        bookings: list[Booking],
        users_by_id: dict[int, User],
    ) -> list[Booking]:
        return sorted(bookings, key=lambda b: b.id or 0)
