"""Tests for shared domain plain data classes, enums, and exceptions (Task 3.1)."""

from datetime import date, datetime, time, timedelta

from app.domain.booking import Booking
from app.domain.enums import BookingStatus, ResourceType, UserRole
from app.domain.exceptions import (
    BookingConflictError,
    DomainError,
    InvalidStateTransitionError,
    NotFoundError,
    UnauthorizedActionError,
    ValidationError,
)
from app.domain.observer import BookingEvent, Notification
from app.domain.resource import Resource
from app.domain.user import User


def test_domain_enums_have_expected_values() -> None:
    assert UserRole.STUDENT.value == "STUDENT"
    assert UserRole.ADMIN.value == "ADMIN"

    assert ResourceType.CLASSROOM.value == "CLASSROOM"
    assert ResourceType.LABORATORY.value == "LABORATORY"
    assert ResourceType.PROJECTOR.value == "PROJECTOR"

    assert BookingStatus.PENDING.value == "PENDING"
    assert BookingStatus.APPROVED.value == "APPROVED"
    assert BookingStatus.REJECTED.value == "REJECTED"
    assert BookingStatus.CANCELLED.value == "CANCELLED"


def test_domain_exceptions_inherit_from_domain_error() -> None:
    for exc_cls in (
        ValidationError,
        NotFoundError,
        UnauthorizedActionError,
        BookingConflictError,
        InvalidStateTransitionError,
    ):
        assert issubclass(exc_cls, DomainError)


def test_plain_domain_dataclasses_store_fields() -> None:
    tomorrow = date.today() + timedelta(days=1)
    now = datetime.now()

    user = User(id=1, name="Sara Khan", email="student1@bahria.edu.pk", role=UserRole.STUDENT)
    resource = Resource(
        id=1,
        name="CS Lab 1",
        resource_type=ResourceType.LABORATORY,
        location="Block A",
        capacity=30,
        metadata="30 PCs",
    )
    booking = Booking(
        id=10,
        user_id=1,
        resource_id=1,
        booking_date=tomorrow,
        start_time=time(9, 0),
        end_time=time(10, 0),
        purpose="SDA Lab Practice",
        status=BookingStatus.PENDING,
        rejection_reason=None,
        created_at=now,
    )
    notification = Notification(
        id=5,
        user_id=1,
        booking_id=10,
        message="Booking #10 approved.",
        created_at=now,
    )
    event = BookingEvent(
        booking_id=10,
        target_user_id=1,
        status=BookingStatus.APPROVED,
        message="Booking #10 approved.",
    )

    assert user.role == UserRole.STUDENT
    assert resource.resource_type == ResourceType.LABORATORY
    assert booking.booking_date == tomorrow
    assert booking.status == BookingStatus.PENDING
    assert notification.booking_id == 10
    assert event.target_user_id == 1
