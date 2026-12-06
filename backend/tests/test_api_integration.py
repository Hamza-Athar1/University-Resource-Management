"""End-to-end FastAPI TestClient integration tests using isolated tmp_path DB (Task 4.5)."""

from datetime import date, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    app = create_app(str(tmp_path / "test.db"))
    return TestClient(app)


def test_login_switch_role(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    resp = client.post("/login", data={"user_id": "3"}, follow_redirects=False)
    assert resp.status_code == 303
    assert resp.headers["location"] == "/"
    assert resp.cookies.get("user_id") == "3"


def test_list_and_filter_resources(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    all_resp = client.get("/", headers={"X-User-Id": "1"}, follow_redirects=False)
    assert all_resp.status_code == 200
    assert "Room 101" in all_resp.text
    assert "CS Lab 1" in all_resp.text
    assert "Epson Projector 1" in all_resp.text

    lab_resp = client.get(
        "/?resource_type=LABORATORY", headers={"X-User-Id": "1"}, follow_redirects=False
    )
    assert lab_resp.status_code == 200
    assert "CS Lab 1" in lab_resp.text
    assert "Room 101" not in lab_resp.text


def test_booking_approval_conflict_and_notifications_flow(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    # Student 1 and Student 2 submit competing PENDING bookings for Resource #2 (CS Lab 1).
    r1 = client.post(
        "/bookings",
        headers={"X-User-Id": "1"},
        data={
            "resource_id": "2",
            "booking_date": tomorrow,
            "start_time": "10:00",
            "end_time": "12:00",
            "purpose": "Student 1 Lab",
        },
        follow_redirects=False,
    )
    assert r1.status_code == 303

    r2 = client.post(
        "/bookings",
        headers={"X-User-Id": "2"},
        data={
            "resource_id": "2",
            "booking_date": tomorrow,
            "start_time": "11:00",
            "end_time": "13:00",
            "purpose": "Student 2 Lab",
        },
        follow_redirects=False,
    )
    assert r2.status_code == 303

    # Admin (#3) approves booking #1 -> 303 redirect to /admin.
    approve1 = client.post(
        "/bookings/1/approve", headers={"X-User-Id": "3"}, follow_redirects=False
    )
    assert approve1.status_code == 303

    # New request overlapping the already APPROVED slot returns 409 with error banner.
    clash = client.post(
        "/bookings",
        headers={"X-User-Id": "2"},
        data={
            "resource_id": "2",
            "booking_date": tomorrow,
            "start_time": "10:00",
            "end_time": "11:00",
            "purpose": "Clash",
        },
        follow_redirects=False,
    )
    assert clash.status_code == 409
    assert "approved booking" in clash.text.lower()

    # Admin tries approving competing pending booking #2 -> 409 Conflict with error banner.
    approve2 = client.post(
        "/bookings/2/approve", headers={"X-User-Id": "3"}, follow_redirects=False
    )
    assert approve2.status_code == 409
    assert "cannot approve" in approve2.text.lower()

    # Admin rejects booking #2 with reason -> 303.
    reject2 = client.post(
        "/bookings/2/reject",
        headers={"X-User-Id": "3"},
        data={"reason": "Slot taken"},
        follow_redirects=False,
    )
    assert reject2.status_code == 303

    # Student 1 sees approval notification; Student 2 sees rejection notification.
    n1 = client.get("/notifications", headers={"X-User-Id": "1"}, follow_redirects=False)
    assert n1.status_code == 200
    assert "approved" in n1.text.lower()

    n2 = client.get("/notifications", headers={"X-User-Id": "2"}, follow_redirects=False)
    assert n2.status_code == 200
    assert "Slot taken" in n2.text

    # Student 1 self-cancels booking #1 -> 303 and emits 0 extra notifications.
    cancel1 = client.post(
        "/bookings/1/cancel", headers={"X-User-Id": "1"}, follow_redirects=False
    )
    assert cancel1.status_code == 303

    n1_after = client.get("/notifications", headers={"X-User-Id": "1"}, follow_redirects=False)
    assert n1_after.text.lower().count("booking #1") == 1

    # Illegal transition: Admin tries approving already CANCELLED booking #1 -> 409.
    illegal = client.post(
        "/bookings/1/approve", headers={"X-User-Id": "3"}, follow_redirects=False
    )
    assert illegal.status_code == 409
    assert "cannot approve" in illegal.text.lower()


def test_student_cannot_approve_or_reject_returns_403(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    client.post(
        "/bookings",
        headers={"X-User-Id": "1"},
        data={
            "resource_id": "1",
            "booking_date": tomorrow,
            "start_time": "09:00",
            "end_time": "10:00",
            "purpose": "Study",
        },
        follow_redirects=False,
    )

    resp_approve = client.post(
        "/bookings/1/approve", headers={"X-User-Id": "1"}, follow_redirects=False
    )
    assert resp_approve.status_code == 403

    resp_reject = client.post(
        "/bookings/1/reject",
        headers={"X-User-Id": "1"},
        data={"reason": "Unauthorized"},
        follow_redirects=False,
    )
    assert resp_reject.status_code == 403


def test_student_cancel_other_student_booking_returns_403(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    # Student 1 creates booking #1.
    client.post(
        "/bookings",
        headers={"X-User-Id": "1"},
        data={
            "resource_id": "1",
            "booking_date": tomorrow,
            "start_time": "09:00",
            "end_time": "10:00",
            "purpose": "Student 1 Room",
        },
        follow_redirects=False,
    )

    # Student 2 tries cancelling Student 1's booking -> 403 with error banner.
    resp = client.post(
        "/bookings/1/cancel", headers={"X-User-Id": "2"}, follow_redirects=False
    )
    assert resp.status_code == 403
    assert "only the booking owner or an admin" in resp.text.lower()


def test_base_layout_renders_nav_role_switcher_and_admin_link(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    student_resp = client.get("/", headers={"X-User-Id": "1"}, follow_redirects=False)
    assert student_resp.status_code == 200
    assert "pico.min.css" in student_resp.text
    assert 'action="/login"' in student_resp.text
    assert "Sara Khan" in student_resp.text
    assert "Ali Raza" in student_resp.text
    assert "Lab-in-Charge Bilal" in student_resp.text
    assert 'href="/bookings"' in student_resp.text
    assert 'href="/notifications"' in student_resp.text
    assert 'href="/admin"' not in student_resp.text

    admin_resp = client.get("/", headers={"X-User-Id": "3"}, follow_redirects=False)
    assert admin_resp.status_code == 200
    assert 'href="/admin"' in admin_resp.text
