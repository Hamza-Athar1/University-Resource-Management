"""Booking request, cancellation, and Admin approval routes (Presentation layer)."""

from datetime import date, time, timedelta
from urllib.parse import quote_plus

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


def _admin_context(facade, current_user, msg: str | None = None, error: str | None = None) -> dict:
    pending = []
    approved = []
    try:
        pending = facade.list_pending_bookings(current_user.id)
        approved = facade.list_approved_bookings(current_user.id)
    except DomainError:
        pass
    return {
        "current_user": current_user,
        "users": facade.list_users(),
        "bookings": pending,
        "approved_bookings": approved,
        "resources_by_id": {r.id: r for r in facade.list_resources()},
        "users_by_id": {u.id: u for u in facade.list_users()},
        "msg": msg,
        "error": error,
    }


@router.get("/bookings")
def my_bookings(request: Request, msg: str | None = None):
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
            "msg": msg,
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

        created = facade.create_booking(
            user_id=current_user.id,
            resource_id=resource_id,
            booking_date=parsed_date,
            start_time=parsed_start,
            end_time=parsed_end,
            purpose=purpose,
        )
        flash = quote_plus(f"Booking #{created.id} submitted (Pending Admin approval).")
        return RedirectResponse(url=f"/bookings?msg={flash}", status_code=303)
    except DomainError as exc:
        return templates.TemplateResponse(
            request=request,
            name="resources.html",
            context={
                "current_user": current_user,
                "users": facade.list_users(),
                "resources": facade.list_resources(),
                "selected_type": "",
                "default_date": (date.today() + timedelta(days=1)).isoformat(),
                "msg": None,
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
        flash = quote_plus(f"Booking #{booking_id} cancelled and time slot freed.")
        return RedirectResponse(url=f"/bookings?msg={flash}", status_code=303)
    except DomainError as exc:
        return templates.TemplateResponse(
            request=request,
            name="my_bookings.html",
            context={
                "current_user": current_user,
                "users": facade.list_users(),
                "bookings": facade.list_user_bookings(current_user.id),
                "resources_by_id": {r.id: r for r in facade.list_resources()},
                "msg": None,
                "error": str(exc),
            },
            status_code=domain_error_status(exc),
        )


@router.get("/admin")
def admin_queue(request: Request, msg: str | None = None):
    facade = get_facade(request)
    current_user = facade.get_user(get_current_user_id(request))
    try:
        facade.list_pending_bookings(current_user.id)
        return templates.TemplateResponse(
            request=request,
            name="admin_queue.html",
            context=_admin_context(facade, current_user, msg=msg),
        )
    except DomainError as exc:
        return templates.TemplateResponse(
            request=request,
            name="admin_queue.html",
            context=_admin_context(facade, current_user, error=str(exc)),
            status_code=domain_error_status(exc),
        )


@router.post("/bookings/{booking_id}/approve")
def approve_booking(request: Request, booking_id: int):
    facade = get_facade(request)
    current_user = facade.get_user(get_current_user_id(request))
    try:
        facade.approve_booking(booking_id, current_user.id)
        flash = quote_plus(f"Booking #{booking_id} approved and owner notified.")
        return RedirectResponse(url=f"/admin?msg={flash}", status_code=303)
    except DomainError as exc:
        return templates.TemplateResponse(
            request=request,
            name="admin_queue.html",
            context=_admin_context(facade, current_user, error=str(exc)),
            status_code=domain_error_status(exc),
        )


@router.post("/bookings/{booking_id}/reject")
def reject_booking(request: Request, booking_id: int, reason: str | None = Form(default=None)):
    facade = get_facade(request)
    current_user = facade.get_user(get_current_user_id(request))
    try:
        facade.reject_booking(booking_id, current_user.id, reason)
        flash = quote_plus(f"Booking #{booking_id} rejected and owner notified.")
        return RedirectResponse(url=f"/admin?msg={flash}", status_code=303)
    except DomainError as exc:
        return templates.TemplateResponse(
            request=request,
            name="admin_queue.html",
            context=_admin_context(facade, current_user, error=str(exc)),
            status_code=domain_error_status(exc),
        )
