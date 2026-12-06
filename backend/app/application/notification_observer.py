"""Concrete Observer subscriber (Application layer) persisting notifications to SQLite.

Lives in application/ so it can import NotificationRepository (infrastructure/)
and BookingObserver (domain/) without violating strict top-down layering.
"""

from app.domain.enums import BookingStatus
from app.domain.observer import BookingEvent, BookingObserver
from app.infrastructure.notification_repository import NotificationRepository


class DatabaseNotificationObserver(BookingObserver):
    """Saves in-app notifications for booking owners on Admin actions."""

    def __init__(self, notification_repo: NotificationRepository) -> None:
        self._repo = notification_repo

    def update(self, event: BookingEvent) -> None:
        # Owner cancelling their own booking emits no notification.
        if (
            event.status == BookingStatus.CANCELLED
            and event.actor_user_id is not None
            and event.actor_user_id == event.target_user_id
        ):
            return
        self._repo.create(event.target_user_id, event.booking_id, event.message)
