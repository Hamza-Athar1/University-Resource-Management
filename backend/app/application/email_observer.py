"""Second concrete Observer (Application layer) simulating outbound email alerts.

Demonstrates Observer extensibility: attached to BookingEventSubject alongside
DatabaseNotificationObserver without modifying BookingFacade or domain/.
"""

from app.domain.enums import BookingStatus
from app.domain.observer import BookingEvent, BookingObserver
from app.infrastructure.user_repository import UserRepository


class EmailNotificationObserver(BookingObserver):
    """Records simulated outbound email notifications for booking owners."""

    def __init__(self, user_repo: UserRepository) -> None:
        self._users = user_repo
        self.sent_emails: list[dict[str, str]] = []

    def update(self, event: BookingEvent) -> None:
        # Owner cancelling their own booking emits no email.
        if (
            event.status == BookingStatus.CANCELLED
            and event.actor_user_id is not None
            and event.actor_user_id == event.target_user_id
        ):
            return
        owner = self._users.get_by_id(event.target_user_id)
        if owner is None:
            return
        self.sent_emails.append(
            {
                "to": owner.email,
                "subject": f"[URBS] Booking #{event.booking_id} {event.status.value}",
                "body": event.message,
            }
        )
