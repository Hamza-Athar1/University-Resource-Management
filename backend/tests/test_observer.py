"""Unit tests for the Observer pattern and notification recipient policy (Task 4.3)."""

from datetime import date, datetime, time, timedelta

from app.application.notification_observer import DatabaseNotificationObserver
from app.domain.booking import Booking
from app.domain.enums import BookingStatus, ResourceType
from app.domain.observer import BookingEvent, BookingEventSubject
from app.domain.resource_factory import ResourceFactoryRegistry
from app.infrastructure.booking_repository import BookingRepository
from app.infrastructure.database import DatabaseConnection
from app.infrastructure.notification_repository import NotificationRepository
from app.infrastructure.resource_repository import ResourceRepository
from app.infrastructure.user_repository import UserRepository


def _setup_booking_context():
    db = DatabaseConnection(":memory:")
    db.init_schema()
    db.seed_demo_users()
    users = UserRepository(db).list_all()
    student1_id = users[0].id
    admin_id = users[2].id
    resource = ResourceRepository(db).create(
        ResourceFactoryRegistry.get_creator(ResourceType.LABORATORY).create_resource(
            None, "CS Lab 1", "Block A", 30, "30 PCs"
        )
    )
    booking = BookingRepository(db).create(
        Booking(
            id=None,
            user_id=student1_id,
            resource_id=resource.id,
            booking_date=date.today() + timedelta(days=1),
            start_time=time(10, 0),
            end_time=time(11, 0),
            purpose="Lab Practice",
            created_at=datetime.now(),
        )
    )
    return db, student1_id, admin_id, booking.id


def test_observer_notifies_owner_on_admin_approve_reject_and_cancel() -> None:
    db, student1_id, admin_id, booking_id = _setup_booking_context()
    notif_repo = NotificationRepository(db)
    observer = DatabaseNotificationObserver(notif_repo)
    subject = BookingEventSubject()
    subject.attach(observer)

    subject.notify(
        BookingEvent(booking_id, student1_id, BookingStatus.APPROVED, "Approved by Admin", admin_id)
    )
    subject.notify(
        BookingEvent(booking_id, student1_id, BookingStatus.REJECTED, "Rejected by Admin", admin_id)
    )
    subject.notify(
        BookingEvent(booking_id, student1_id, BookingStatus.CANCELLED, "Cancelled by Admin", admin_id)
    )

    saved = notif_repo.list_by_user(student1_id)
    assert len(saved) == 3
    assert {n.message for n in saved} == {
        "Approved by Admin",
        "Rejected by Admin",
        "Cancelled by Admin",
    }
    db.close()


def test_owner_self_cancel_emits_zero_notifications() -> None:
    db, student1_id, _admin_id, booking_id = _setup_booking_context()
    notif_repo = NotificationRepository(db)
    observer = DatabaseNotificationObserver(notif_repo)
    subject = BookingEventSubject()
    subject.attach(observer)

    # Actor is the booking owner cancelling their own booking -> 0 notifications.
    subject.notify(
        BookingEvent(
            booking_id=booking_id,
            target_user_id=student1_id,
            status=BookingStatus.CANCELLED,
            message="Cancelled by owner",
            actor_user_id=student1_id,
        )
    )

    assert notif_repo.list_by_user(student1_id) == []
    db.close()


def test_detach_stops_observer_from_receiving_events() -> None:
    db, student1_id, admin_id, booking_id = _setup_booking_context()
    notif_repo = NotificationRepository(db)
    observer = DatabaseNotificationObserver(notif_repo)
    subject = BookingEventSubject()
    subject.attach(observer)
    subject.detach(observer)

    subject.notify(
        BookingEvent(booking_id, student1_id, BookingStatus.APPROVED, "Should not save", admin_id)
    )

    assert notif_repo.list_by_user(student1_id) == []
    db.close()
