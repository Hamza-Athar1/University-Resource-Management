"""Unit tests for BookingFacade (Structural Facade, conflicts, roles, Observer) (Task 4.4)."""

from datetime import date, time, timedelta

import pytest

from app.application.booking_facade import BookingFacade
from app.application.notification_observer import DatabaseNotificationObserver
from app.domain.enums import BookingStatus, ResourceType
from app.domain.exceptions import (
    BookingConflictError,
    InvalidStateTransitionError,
    UnauthorizedActionError,
    ValidationError,
)
from app.domain.observer import BookingEventSubject
from app.domain.resource_factory import ResourceFactoryRegistry
from app.infrastructure.booking_repository import BookingRepository
from app.infrastructure.database import DatabaseConnection
from app.infrastructure.notification_repository import NotificationRepository
from app.infrastructure.resource_repository import ResourceRepository
from app.infrastructure.user_repository import UserRepository


def _build_facade():
    db = DatabaseConnection(":memory:")
    db.init_schema()
    db.seed_demo_users()

    user_repo = UserRepository(db)
    resource_repo = ResourceRepository(db)
    booking_repo = BookingRepository(db)
    notification_repo = NotificationRepository(db)

    # Seed one demo resource through ResourceFactoryRegistry (single creation path).
    lab = ResourceFactoryRegistry.get_creator(ResourceType.LABORATORY).create_resource(
        None, "CS Lab 1", "Block A", 30, "30 PCs"
    )
    resource_repo.create(lab)

    subject = BookingEventSubject()
    subject.attach(DatabaseNotificationObserver(notification_repo))
    facade = BookingFacade(user_repo, resource_repo, booking_repo, notification_repo, subject)

    users = user_repo.list_all()
    student1_id, student2_id, admin_id = users[0].id, users[1].id, users[2].id
    return db, facade, student1_id, student2_id, admin_id, lab.id


def test_create_booking_validation_and_approved_conflict() -> None:
    db, facade, student1_id, student2_id, admin_id, lab_id = _build_facade()
    tomorrow = date.today() + timedelta(days=1)

    # Invalid campus hours rejected by Booking.validate_time_slot()
    with pytest.raises(ValidationError):
        facade.create_booking(student1_id, lab_id, tomorrow, time(18, 0), time(19, 0), "Late")

    # Competing PENDING requests on an unapproved slot are allowed.
    b1 = facade.create_booking(student1_id, lab_id, tomorrow, time(9, 0), time(10, 0), "Lab A")
    b2 = facade.create_booking(student2_id, lab_id, tomorrow, time(9, 30), time(10, 30), "Lab B")
    assert b1.status == BookingStatus.PENDING
    assert b2.status == BookingStatus.PENDING

    # Approve b1; now new requests overlapping 09:00-10:00 fail immediately.
    facade.approve_booking(b1.id, admin_id)
    with pytest.raises(BookingConflictError):
        facade.create_booking(student2_id, lab_id, tomorrow, time(9, 0), time(10, 0), "Clash")

    # Back-to-back touching slot (10:00-11:00) is allowed.
    b3 = facade.create_booking(student2_id, lab_id, tomorrow, time(10, 0), time(11, 0), "Next")
    assert b3.status == BookingStatus.PENDING
    db.close()


def test_rejects_overlapping_approval() -> None:
    db, facade, student1_id, student2_id, admin_id, lab_id = _build_facade()
    tomorrow = date.today() + timedelta(days=1)

    b1 = facade.create_booking(student1_id, lab_id, tomorrow, time(10, 0), time(12, 0), "Class 1")
    b2 = facade.create_booking(student2_id, lab_id, tomorrow, time(11, 0), time(13, 0), "Class 2")

    facade.approve_booking(b1.id, admin_id)

    # Approving competing b2 must fail with BookingConflictError and leave b2 PENDING.
    with pytest.raises(BookingConflictError):
        facade.approve_booking(b2.id, admin_id)

    pending_ids = [b.id for b in facade.list_pending_bookings(admin_id)]
    assert b2.id in pending_ids
    db.close()


def test_student_cannot_cancel_another_students_booking() -> None:
    db, facade, student1_id, student2_id, _admin_id, lab_id = _build_facade()
    tomorrow = date.today() + timedelta(days=1)

    b1 = facade.create_booking(student1_id, lab_id, tomorrow, time(9, 0), time(10, 0), "Mine")

    with pytest.raises(UnauthorizedActionError):
        facade.cancel_booking(b1.id, student2_id)
    db.close()


def test_student_cannot_approve_or_reject_or_list_pending() -> None:
    db, facade, student1_id, _student2_id, _admin_id, lab_id = _build_facade()
    tomorrow = date.today() + timedelta(days=1)

    b1 = facade.create_booking(student1_id, lab_id, tomorrow, time(9, 0), time(10, 0), "Study")

    with pytest.raises(UnauthorizedActionError):
        facade.list_pending_bookings(student1_id)
    with pytest.raises(UnauthorizedActionError):
        facade.approve_booking(b1.id, student1_id)
    with pytest.raises(UnauthorizedActionError):
        facade.reject_booking(b1.id, student1_id, "Nope")
    db.close()


def test_notifications_on_admin_actions_and_none_on_owner_self_cancel() -> None:
    db, facade, student1_id, student2_id, admin_id, lab_id = _build_facade()
    tomorrow = date.today() + timedelta(days=1)

    # 1. Owner self-cancel -> 0 notifications.
    own = facade.create_booking(student1_id, lab_id, tomorrow, time(8, 0), time(9, 0), "Self")
    facade.cancel_booking(own.id, student1_id)
    assert facade.list_notifications(student1_id) == []

    # Illegal approval on a cancelled booking raises InvalidStateTransitionError.
    with pytest.raises(InvalidStateTransitionError):
        facade.approve_booking(own.id, admin_id)

    # 2. Admin approve + Admin cancel -> 2 notifications for owner.
    b1 = facade.create_booking(student1_id, lab_id, tomorrow, time(9, 0), time(10, 0), "Approved")
    facade.approve_booking(b1.id, admin_id)
    facade.cancel_booking(b1.id, admin_id)
    assert len(facade.list_notifications(student1_id)) == 2

    # 3. Admin reject -> 1 notification for student2.
    b2 = facade.create_booking(student2_id, lab_id, tomorrow, time(11, 0), time(12, 0), "Rejected")
    facade.reject_booking(b2.id, admin_id, "Maintenance")
    notifs_s2 = facade.list_notifications(student2_id)
    assert len(notifs_s2) == 1
    assert "Maintenance" in notifs_s2[0].message
    db.close()
