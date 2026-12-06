"""Booking request, cancellation, and Admin approval routes (Presentation layer)."""

from datetime import date, time

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse

from app.domain.exceptions import DomainError, ValidationError
from app.presentation.dependencies import (
    domain_error_status,
    get_current_user_id,
    get_facade,
    templates,
)

router = APIRouter()


@router.get("/bookings")
def my_bookings(request: Request):
    facade = get_facade(request)
    current_user = facade.get_user(get_current_user_id(request))
    return templates.TemplateResponse(
        request=request,
        name="my_bookings.html",
        context={
            "current_user": current_user,
            "users": facade.list_users(),
            "bookings": facade.list_user_bookings(current_user.id),
            "resources_by_id": {r.id: r for r in facade.list_resources()},
            "error": None,
        },
    )


@router.post("/bookings")
def create_booking(
    request: Request,
    resource_id: int = Form(...),
    booking_date: str = Form(...),
    start_time: str = Form(...),
    end_time: str = Form(...),
    purpose: str = Form(...),
):
    facade = get_facade(request)
    current_user = facade.get_user(get_current_user_id(request))
    try:
        try:
            parsed_date = date.fromisoformat(booking_date)
            parsed_start = time.fromisoformat(start_time)
            parsed_end = time.fromisoformat(end_time)
        except ValueError as exc:
            raise ValidationError("Invalid date or time format.") from exc

        facade.create_booking(
            user_id=current_user.id,
            resource_id=resource_id,
            booking_date=parsed_date,
            start_time=parsed_start,
            end_time=parsed_end,
            purpose=purpose,
        )
        return RedirectResponse(url="/bookings", status_code=303)
    except DomainError as exc:
        return templates.TemplateResponse(
            request=request,
            name="resources.html",
            context={
                "current_user": current_user,
                "users": facade.list_users(),
                "resources": facade.list_resources(),
                "selected_type": "",
                "error": str(exc),
            },
            status_code=domain_error_status(exc),
        )


@router.post("/bookings/{booking_id}/cancel")
def cancel_booking(request: Request, booking_id: int):
    facade = get_facade(request)
    current_user = facade.get_user(get_current_user_id(request))
    try:
        facade.cancel_booking(booking_id, current_user.id)
        return RedirectResponse(url="/bookings", status_code=303)
    except DomainError as exc:
        return templates.TemplateResponse(
            request=request,
            name="my_bookings.html",
            context={
                "current_user": current_user,
                "users": facade.list_users(),
                "bookings": facade.list_user_bookings(current_user.id),
                "resources_by_id": {r.id: r for r in facade.list_resources()},
                "error": str(exc),
            },
            status_code=domain_error_status(exc),
        )


@router.get("/admin")
def admin_queue(request: Request):
    facade = get_facade(request)
    current_user = facade.get_user(get_current_user_id(request))
    try:
        pending = facade.list_pending_bookings(current_user.id)
        return templates.TemplateResponse(
            request=request,
            name="admin_queue.html",
            context={
                "current_user": current_user,
                "users": facade.list_users(),
                "bookings": pending,
                "resources_by_id": {r.id: r for r in facade.list_resources()},
                "users_by_id": {u.id: u for u in facade.list_users()},
                "error": None,
            },
        )
    except DomainError as exc:
        return templates.TemplateResponse(
            request=request,
            name="admin_queue.html",
            context={
                "current_user": current_user,
                "users": facade.list_users(),
                "bookings": [],
                "resources_by_id": {},
                "users_by_id": {},
                "error": str(exc),
            },
            status_code=domain_error_status(exc),
        )


@router.post("/bookings/{booking_id}/approve")
def approve_booking(request: Request, booking_id: int):
    facade = get_facade(request)
    current_user = facade.get_user(get_current_user_id(request))
    try:
        facade.approve_booking(booking_id, current_user.id)
        return RedirectResponse(url="/admin", status_code=303)
    except DomainError as exc:
        pending = []
        try:
            pending = facade.list_pending_bookings(current_user.id)
        except DomainError:
            pass
        return templates.TemplateResponse(
            request=request,
            name="admin_queue.html",
            context={
                "current_user": current_user,
                "users": facade.list_users(),
                "bookings": pending,
                "resources_by_id": {r.id: r for r in facade.list_resources()},
                "users_by_id": {u.id: u for u in facade.list_users()},
                "error": str(exc),
            },
            status_code=domain_error_status(exc),
        )


@router.post("/bookings/{booking_id}/reject")
def reject_booking(request: Request, booking_id: int, reason: str | None = Form(default=None)):
    facade = get_facade(request)
    current_user = facade.get_user(get_current_user_id(request))
    try:
        facade.reject_booking(booking_id, current_user.id, reason)
        return RedirectResponse(url="/admin", status_code=303)
    except DomainError as exc:
        pending = []
        try:
            pending = facade.list_pending_bookings(current_user.id)
        except DomainError:
            pass
        return templates.TemplateResponse(
            request=request,
            name="admin_queue.html",
            context={
                "current_user": current_user,
                "users": facade.list_users(),
                "bookings": pending,
                "resources_by_id": {r.id: r for r in facade.list_resources()},
                "users_by_id": {u.id: u for u in facade.list_users()},
                "error": str(exc),
            },
            status_code=domain_error_status(exc),
        )
