"""Tests for Section 3 post-MVP features: Auth, PriorityStrategy, Admin Resource CRUD, EmailObserver."""

from datetime import date, datetime, time, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.application.email_observer import EmailNotificationObserver
from app.domain.auth import hash_password, sign_user_id, verify_password, verify_signed_token
from app.domain.booking import Booking
from app.domain.enums import BookingStatus, ResourceType, UserRole
from app.domain.observer import BookingEvent, BookingEventSubject
from app.domain.priority_strategy import (
    FacultyFirstPriorityStrategy,
    FirstComeFirstServedStrategy,
)
from app.domain.user import User
from app.infrastructure.database import DatabaseConnection
from app.infrastructure.user_repository import UserRepository
from app.main import create_app


def test_password_hashing_and_signed_session_tokens() -> None:
    hashed = hash_password("student123", salt="test-salt")
    assert hashed != "student123"
    assert verify_password("student123", hashed) is True
    assert verify_password("wrongpass", hashed) is False

    token = sign_user_id(2, secret="demo-secret")
    assert verify_signed_token(token, secret="demo-secret") == 2
    assert verify_signed_token(token + "tampered", secret="demo-secret") is None


def test_priority_strategy_faculty_first_vs_fcfs() -> None:
    tomorrow = date.today() + timedelta(days=1)
    users_by_id = {
        1: User(1, "Sara", "student1@bahria.edu.pk", UserRole.STUDENT),
        4: User(4, "Dr. Tariq", "faculty1@bahria.edu.pk", UserRole.FACULTY),
    }
    b_student = Booking(1, 1, 1, tomorrow, time(9, 0), time(10, 0), "Student Req", created_at=datetime.now())
    b_faculty = Booking(2, 4, 1, tomorrow, time(9, 0), time(10, 0), "Faculty Req", created_at=datetime.now())

    faculty_first = FacultyFirstPriorityStrategy().sort_pending([b_student, b_faculty], users_by_id)
    assert [b.id for b in faculty_first] == [2, 1]

    fcfs = FirstComeFirstServedStrategy().sort_pending([b_faculty, b_student], users_by_id)
    assert [b.id for b in fcfs] == [1, 2]


def test_email_notification_observer_sends_to_owner_and_skips_self_cancel() -> None:
    db = DatabaseConnection(":memory:")
    db.init_schema()
    db.seed_demo_users()
    user_repo = UserRepository(db)
    student1 = user_repo.list_all()[0]

    email_observer = EmailNotificationObserver(user_repo)
    subject = BookingEventSubject()
    subject.attach(email_observer)

    # Admin approval sends email to owner.
    subject.notify(
        BookingEvent(1, student1.id, BookingStatus.APPROVED, "Approved by Admin", actor_user_id=3)
    )
    assert len(email_observer.sent_emails) == 1
    assert email_observer.sent_emails[0]["to"] == "student1@bahria.edu.pk"

    # Owner self-cancel emits 0 additional emails.
    subject.notify(
        BookingEvent(1, student1.id, BookingStatus.CANCELLED, "Self cancel", actor_user_id=student1.id)
    )
    assert len(email_observer.sent_emails) == 1
    db.close()


def test_password_login_admin_resource_crud_and_faculty_priority_flow(tmp_path: Path) -> None:
    app = create_app(str(tmp_path / "sec3.db"))
    client = TestClient(app)
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    # 1. Wrong password -> 401 Unauthorized.
    bad = client.post(
        "/login",
        data={"email": "admin1@bahria.edu.pk", "password": "wrong"},
        follow_redirects=False,
    )
    assert bad.status_code == 401

    # 2. Valid password login sets signed session_token cookie and redirects 303.
    ok = client.post(
        "/login",
        data={"email": "admin1@bahria.edu.pk", "password": "admin123"},
        follow_redirects=False,
    )
    assert ok.status_code == 303
    assert ok.cookies.get("session_token") is not None

    # 3. Student cannot add a resource -> 403; Admin adds & edits a resource -> 303.
    denied = client.post(
        "/resources",
        headers={"X-User-Id": "1"},
        data={
            "resource_type": "CLASSROOM",
            "name": "Room 305",
            "location": "Block C",
            "capacity": "50",
            "metadata": "Smartboard",
        },
        follow_redirects=False,
    )
    assert denied.status_code == 403

    added = client.post(
        "/resources",
        headers={"X-User-Id": "3"},
        data={
            "resource_type": "CLASSROOM",
            "name": "Room 305",
            "location": "Block C",
            "capacity": "50",
            "metadata": "Smartboard",
        },
        follow_redirects=False,
    )
    assert added.status_code == 303

    edited = client.post(
        "/resources/4/edit",
        headers={"X-User-Id": "3"},
        data={
            "name": "Room 305 (Renovated)",
            "location": "Block C, 3rd Floor",
            "capacity": "60",
            "metadata": "Dual Projectors",
        },
        follow_redirects=False,
    )
    assert edited.status_code == 303
    page = client.get("/", headers={"X-User-Id": "3"})
    assert "Room 305 (Renovated)" in page.text

    # 4. Student submits #1 first, Faculty (#4) submits #2 second -> Faculty appears FIRST on /admin.
    client.post(
        "/bookings",
        headers={"X-User-Id": "1"},
        data={
            "resource_id": "2",
            "booking_date": tomorrow,
            "start_time": "10:00",
            "end_time": "11:00",
            "purpose": "Student First",
        },
        follow_redirects=False,
    )
    client.post(
        "/bookings",
        headers={"X-User-Id": "4"},
        data={
            "resource_id": "2",
            "booking_date": tomorrow,
            "start_time": "10:00",
            "end_time": "11:00",
            "purpose": "Faculty Urgent",
        },
        follow_redirects=False,
    )
    admin_page = client.get("/admin", headers={"X-User-Id": "3"})
    assert admin_page.status_code == 200
    assert "FACULTY PRIORITY" in admin_page.text
    assert admin_page.text.index("Faculty Urgent") < admin_page.text.index("Student First")

    # 5. Approving Faculty #2 triggers both DB notification AND EmailNotificationObserver.
    client.post("/bookings/2/approve", headers={"X-User-Id": "3"}, follow_redirects=False)
    assert len(app.state.email_observer.sent_emails) == 1
    assert app.state.email_observer.sent_emails[0]["to"] == "faculty1@bahria.edu.pk"
