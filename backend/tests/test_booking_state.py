"""Unit tests for the State pattern, Booking rules, and repository hydration (Task 4.2)."""

from datetime import date, datetime, time, timedelta

import pytest

from app.domain.booking import Booking
from app.domain.booking_state import (
    ApprovedState,
    CancelledState,
    PendingState,
    RejectedState,
    state_from_status,
)
from app.domain.enums import BookingStatus, ResourceType
from app.domain.exceptions import InvalidStateTransitionError, ValidationError
from app.domain.resource_factory import ResourceFactoryRegistry
from app.infrastructure.booking_repository import BookingRepository
from app.infrastructure.database import DatabaseConnection
from app.infrastructure.resource_repository import ResourceRepository
from app.infrastructure.user_repository import UserRepository


def _make_booking(
    booking_date: date | None = None,
    start: time = time(9, 0),
    end: time = time(10, 0),
    purpose: str = "SDA Lab Session",
) -> Booking:
    return Booking(
        id=1,
        user_id=1,
        resource_id=1,
        booking_date=booking_date or (date.today() + timedelta(days=1)),
        start_time=start,
        end_time=end,
        purpose=purpose,
        created_at=datetime.now(),
    )


def test_valid_state_transitions_and_derived_status_property() -> None:
    b1 = _make_booking()
    assert isinstance(b1.state, PendingState)
    assert b1.status == BookingStatus.PENDING

    b1.approve()
    assert isinstance(b1.state, ApprovedState)
    assert b1.status == BookingStatus.APPROVED

    b1.cancel()
    assert isinstance(b1.state, CancelledState)
    assert b1.status == BookingStatus.CANCELLED

    b2 = _make_booking()
    b2.reject("Lab under maintenance")
    assert isinstance(b2.state, RejectedState)
    assert b2.status == BookingStatus.REJECTED
    assert b2.rejection_reason == "Lab under maintenance"

    b3 = _make_booking()
    b3.cancel()
    assert isinstance(b3.state, CancelledState)
    assert b3.status == BookingStatus.CANCELLED


def test_illegal_state_transitions_raise_invalid_state_transition_error() -> None:
    approved = _make_booking()
    approved.approve()
    with pytest.raises(InvalidStateTransitionError):
        approved.approve()
    with pytest.raises(InvalidStateTransitionError):
        approved.reject("Too late")

    rejected = _make_booking()
    rejected.reject("No capacity")
    with pytest.raises(InvalidStateTransitionError):
        rejected.approve()
    with pytest.raises(InvalidStateTransitionError):
        rejected.cancel()

    cancelled = _make_booking()
    cancelled.cancel()
    with pytest.raises(InvalidStateTransitionError):
        cancelled.approve()
    with pytest.raises(InvalidStateTransitionError):
        cancelled.reject("Already cancelled")
    with pytest.raises(InvalidStateTransitionError):
        cancelled.cancel()


def test_state_from_status_returns_expected_state_objects() -> None:
    assert isinstance(state_from_status(BookingStatus.PENDING), PendingState)
    assert isinstance(state_from_status(BookingStatus.APPROVED), ApprovedState)
    assert isinstance(state_from_status(BookingStatus.REJECTED), RejectedState)
    assert isinstance(state_from_status(BookingStatus.CANCELLED), CancelledState)


def test_validate_time_slot_checks_campus_hours_order_and_past_dates() -> None:
    tomorrow = date.today() + timedelta(days=1)
    yesterday = date.today() - timedelta(days=1)

    # Valid campus hours (08:00-18:00)
    _make_booking(booking_date=tomorrow, start=time(8, 0), end=time(18, 0)).validate_time_slot()

    # Past date rejected
    with pytest.raises(ValidationError):
        _make_booking(booking_date=yesterday).validate_time_slot()

    # Outside campus hours rejected
    with pytest.raises(ValidationError):
        _make_booking(booking_date=tomorrow, start=time(7, 30), end=time(9, 0)).validate_time_slot()
    with pytest.raises(ValidationError):
        _make_booking(booking_date=tomorrow, start=time(17, 0), end=time(19, 0)).validate_time_slot()

    # start >= end rejected
    with pytest.raises(ValidationError):
        _make_booking(booking_date=tomorrow, start=time(11, 0), end=time(10, 0)).validate_time_slot()
    with pytest.raises(ValidationError):
        _make_booking(booking_date=tomorrow, start=time(10, 0), end=time(10, 0)).validate_time_slot()

    # Blank purpose rejected
    with pytest.raises(ValidationError):
        _make_booking(booking_date=tomorrow, purpose="   ").validate_time_slot()


def test_overlaps_with_allows_back_to_back_touching_slots() -> None:
    booking = _make_booking(start=time(9, 0), end=time(10, 0))

    assert booking.overlaps_with(time(8, 0), time(9, 0)) is False
    assert booking.overlaps_with(time(10, 0), time(11, 0)) is False
    assert booking.overlaps_with(time(9, 30), time(10, 30)) is True
    assert booking.overlaps_with(time(9, 0), time(10, 0)) is True


def test_booking_repository_rebuilds_state_from_status() -> None:
    db = DatabaseConnection(":memory:")
    db.init_schema()
    db.seed_demo_users()
    user_id = UserRepository(db).list_all()[0].id
    resource = ResourceRepository(db).create(
        ResourceFactoryRegistry.get_creator(ResourceType.CLASSROOM).create_resource(
            None, "Room 201", "Block B", 40, "Projector"
        )
    )
    repo = BookingRepository(db)
    saved = repo.create(_make_booking())
    repo.update_status(saved.id, BookingStatus.APPROVED, None)

    loaded = repo.get_by_id(saved.id)
    assert loaded is not None
    assert isinstance(loaded.state, ApprovedState)
    assert loaded.status == BookingStatus.APPROVED
    db.close()
