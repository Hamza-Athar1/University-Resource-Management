"""Facade pattern (Structural) coordinating all booking use cases (Application layer).

BookingFacade is the sole application orchestrator (no separate BookingService).
Domain rules (campus hours, overlap checks, state transitions) live inside
Booking and BookingState; BookingFacade only coordinates repositories, domain
methods, authorization checks, and Observer notifications.
"""

from datetime import date, time

from app.domain.booking import Booking
from app.domain.enums import BookingStatus, ResourceType, UserRole
from app.domain.exceptions import (
    BookingConflictError,
    NotFoundError,
    UnauthorizedActionError,
)
from app.domain.observer import BookingEvent, BookingEventSubject, Notification
from app.domain.resource import Resource
from app.domain.user import User
from app.infrastructure.booking_repository import BookingRepository
from app.infrastructure.notification_repository import NotificationRepository
from app.infrastructure.resource_repository import ResourceRepository
from app.infrastructure.user_repository import UserRepository


class BookingFacade:
    """Single entry point for web routes to execute university booking workflows."""

    def __init__(
        self,
        user_repo: UserRepository,
        resource_repo: ResourceRepository,
        booking_repo: BookingRepository,
        notification_repo: NotificationRepository,
        subject: BookingEventSubject,
    ) -> None:
        self._users = user_repo
        self._resources = resource_repo
        self._bookings = booking_repo
        self._notifications = notification_repo
        self._subject = subject

    def get_user(self, user_id: int) -> User:
        user = self._users.get_by_id(user_id)
        if user is None:
            raise NotFoundError(f"User #{user_id} not found.")
        return user

    def list_users(self) -> list[User]:
        return self._users.list_all()

    def list_resources(self, resource_type: ResourceType | None = None) -> list[Resource]:
        return self._resources.list_all(resource_type)

    def create_booking(
        self,
        user_id: int,
        resource_id: int,
        booking_date: date,
        start_time: time,
        end_time: time,
        purpose: str,
    ) -> Booking:
        self.get_user(user_id)
        if self._resources.get_by_id(resource_id) is None:
            raise NotFoundError(f"Resource #{resource_id} not found.")

        booking = Booking(
            id=None,
            user_id=user_id,
            resource_id=resource_id,
            booking_date=booking_date,
            start_time=start_time,
            end_time=end_time,
            purpose=purpose.strip(),
        )
        # Delegate campus-hours, past-date, and start < end checks to the domain entity.
        booking.validate_time_slot()

        # Reject immediately if an already APPROVED booking occupies this slot.
        conflicts = self._bookings.find_approved_conflicts(
            resource_id, booking_date, start_time, end_time
        )
        if conflicts:
            raise BookingConflictError(
                "This resource already has an approved booking in the requested time slot."
            )

        return self._bookings.create(booking)

    def list_user_bookings(self, user_id: int) -> list[Booking]:
        self.get_user(user_id)
        return self._bookings.list_by_user(user_id)

    def list_pending_bookings(self, admin_user_id: int) -> list[Booking]:
        self._require_admin(admin_user_id)
        return self._bookings.list_all(status=BookingStatus.PENDING)

    def list_approved_bookings(self, admin_user_id: int) -> list[Booking]:
        self._require_admin(admin_user_id)
        return self._bookings.list_all(status=BookingStatus.APPROVED)

    def approve_booking(self, booking_id: int, admin_user_id: int) -> Booking:
        admin = self._require_admin(admin_user_id)
        booking = self._get_booking_or_raise(booking_id)

        # Recheck overlaps only when the booking is still PENDING; otherwise let State raise 409.
        if booking.status == BookingStatus.PENDING:
            conflicts = self._bookings.find_approved_conflicts(
                booking.resource_id,
                booking.booking_date,
                booking.start_time,
                booking.end_time,
                exclude_booking_id=booking.id,
            )
            if conflicts:
                raise BookingConflictError(
                    "Cannot approve: another approved booking already occupies this time slot."
                )

        booking.approve()
        self._bookings.update_status(booking.id, booking.status, None)
        self._subject.notify(
            BookingEvent(
                booking_id=booking.id,
                target_user_id=booking.user_id,
                status=booking.status,
                message=f"Booking #{booking.id} was approved by {admin.name}.",
                actor_user_id=admin.id,
            )
        )
        return booking

    def reject_booking(
        self,
        booking_id: int,
        admin_user_id: int,
        reason: str | None = None,
    ) -> Booking:
        admin = self._require_admin(admin_user_id)
        booking = self._get_booking_or_raise(booking_id)

        booking.reject(reason)
        self._bookings.update_status(booking.id, booking.status, booking.rejection_reason)
        reason_suffix = f" Reason: {booking.rejection_reason}" if booking.rejection_reason else ""
        self._subject.notify(
            BookingEvent(
                booking_id=booking.id,
                target_user_id=booking.user_id,
                status=booking.status,
                message=f"Booking #{booking.id} was rejected by {admin.name}.{reason_suffix}",
                actor_user_id=admin.id,
            )
        )
        return booking

    def cancel_booking(self, booking_id: int, actor_user_id: int) -> Booking:
        actor = self.get_user(actor_user_id)
        booking = self._get_booking_or_raise(booking_id)

        # Only the booking owner or an Admin may cancel a reservation.
        if actor.role != UserRole.ADMIN and actor.id != booking.user_id:
            raise UnauthorizedActionError("Only the booking owner or an Admin can cancel this booking.")

        booking.cancel()
        self._bookings.update_status(booking.id, booking.status, booking.rejection_reason)

        # Notify owner only when an Admin cancels on their behalf (owner self-cancel emits 0 alerts).
        if actor.id != booking.user_id:
            self._subject.notify(
                BookingEvent(
                    booking_id=booking.id,
                    target_user_id=booking.user_id,
                    status=booking.status,
                    message=f"Booking #{booking.id} was cancelled by {actor.name}.",
                    actor_user_id=actor.id,
                )
            )
        return booking

    def list_notifications(self, user_id: int) -> list[Notification]:
        self.get_user(user_id)
        return self._notifications.list_by_user(user_id)

    def _require_admin(self, user_id: int) -> User:
        user = self.get_user(user_id)
        if user.role != UserRole.ADMIN:
            raise UnauthorizedActionError("Admin role is required for this action.")
        return user

    def _get_booking_or_raise(self, booking_id: int) -> Booking:
        booking = self._bookings.get_by_id(booking_id)
        if booking is None:
            raise NotFoundError(f"Booking #{booking_id} not found.")
        return booking
