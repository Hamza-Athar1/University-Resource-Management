"""Tests for the four SQLite repositories (Task 3.3)."""

from datetime import date, datetime, time, timedelta

from app.domain.booking import Booking
from app.domain.enums import BookingStatus, ResourceType, UserRole
from app.domain.resource import Resource
from app.infrastructure.booking_repository import BookingRepository
from app.infrastructure.database import DatabaseConnection
from app.infrastructure.notification_repository import NotificationRepository
from app.infrastructure.resource_repository import ResourceRepository
from app.infrastructure.user_repository import UserRepository


def _make_db() -> DatabaseConnection:
    db = DatabaseConnection(":memory:")
    db.init_schema()
    db.seed_demo_users()
    return db


def test_user_repository_lists_and_fetches_seeded_users() -> None:
    db = _make_db()
    repo = UserRepository(db)

    users = repo.list_all()
    assert len(users) == 4
    assert users[0].role == UserRole.STUDENT
    assert users[2].role == UserRole.ADMIN
    assert users[3].role == UserRole.FACULTY

    fetched = repo.get_by_id(users[0].id)
    assert fetched is not None
    assert fetched.email == "student1@bahria.edu.pk"
    assert repo.get_by_id(999) is None
    db.close()


def test_resource_repository_creates_fetches_and_filters_by_type() -> None:
    db = _make_db()
    repo = ResourceRepository(db)

    lab = repo.create(
        Resource(
            id=None,
            name="CS Lab 1",
            resource_type=ResourceType.LABORATORY,
            location="Block A",
            capacity=30,
            metadata="30 PCs",
        )
    )
    proj = repo.create(
        Resource(
            id=None,
            name="Epson Projector 1",
            resource_type=ResourceType.PROJECTOR,
            location="AV Desk",
            capacity=1,
            metadata="4000 lumens",
        )
    )

    assert lab.id is not None
    assert repo.get_by_id(lab.id).name == "CS Lab 1"
    assert len(repo.list_all()) == 2
    assert [r.name for r in repo.list_all(ResourceType.LABORATORY)] == ["CS Lab 1"]
    assert [r.name for r in repo.list_all(ResourceType.PROJECTOR)] == [proj.name]
    db.close()


def test_booking_repository_crud_and_approved_conflict_rules() -> None:
    db = _make_db()
    user_id = UserRepository(db).list_all()[0].id
    resource = ResourceRepository(db).create(
        Resource(None, "Room 101", ResourceType.CLASSROOM, "Block B", 40, "Whiteboard")
    )
    repo = BookingRepository(db)
    tomorrow = date.today() + timedelta(days=1)

    booking = repo.create(
        Booking(
            id=None,
            user_id=user_id,
            resource_id=resource.id,
            booking_date=tomorrow,
            start_time=time(9, 0),
            end_time=time(10, 0),
            purpose="Study Group",
            created_at=datetime.now(),
        )
    )
    assert booking.id is not None

    # Pending booking is NOT an approved conflict yet.
    assert repo.find_approved_conflicts(resource.id, tomorrow, time(9, 30), time(10, 30)) == []

    # Approve the booking; now overlapping queries must detect it.
    repo.update_status(booking.id, BookingStatus.APPROVED, None)
    assert repo.get_by_id(booking.id).status == BookingStatus.APPROVED
    assert len(repo.find_approved_conflicts(resource.id, tomorrow, time(9, 30), time(10, 30))) == 1

    # Back-to-back touching slots (08:00-09:00 and 10:00-11:00) must NOT conflict.
    assert repo.find_approved_conflicts(resource.id, tomorrow, time(8, 0), time(9, 0)) == []
    assert repo.find_approved_conflicts(resource.id, tomorrow, time(10, 0), time(11, 0)) == []

    # Excluding the booking itself returns no conflict.
    assert (
        repo.find_approved_conflicts(
            resource.id, tomorrow, time(9, 0), time(10, 0), exclude_booking_id=booking.id
        )
        == []
    )

    assert len(repo.list_by_user(user_id)) == 1
    assert len(repo.list_all(BookingStatus.APPROVED)) == 1
    assert repo.list_all(BookingStatus.PENDING) == []
    db.close()


def test_notification_repository_creates_and_lists_for_owner() -> None:
    db = _make_db()
    users = UserRepository(db).list_all()
    student1_id, student2_id = users[0].id, users[1].id
    resource = ResourceRepository(db).create(
        Resource(None, "Room 102", ResourceType.CLASSROOM, "Block B", 35, "Smartboard")
    )
    booking = BookingRepository(db).create(
        Booking(
            id=None,
            user_id=student1_id,
            resource_id=resource.id,
            booking_date=date.today() + timedelta(days=1),
            start_time=time(11, 0),
            end_time=time(12, 0),
            purpose="Seminar",
            created_at=datetime.now(),
        )
    )

    notif_repo = NotificationRepository(db)
    saved = notif_repo.create(student1_id, booking.id, "Booking approved.")
    assert saved.id is not None

    student1_notifs = notif_repo.list_by_user(student1_id)
    assert len(student1_notifs) == 1
    assert student1_notifs[0].message == "Booking approved."
    assert notif_repo.list_by_user(student2_id) == []
    db.close()
