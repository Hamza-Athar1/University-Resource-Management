"""Shared presentation helpers for simulated user identity, templates, and HTTP error codes."""

from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates

from app.application.booking_facade import BookingFacade
from app.domain.exceptions import (
    BookingConflictError,
    DomainError,
    InvalidStateTransitionError,
    NotFoundError,
    UnauthorizedActionError,
    ValidationError,
)

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def get_facade(request: Request) -> BookingFacade:
    """Return the BookingFacade wired in main.py (composition root)."""
    return request.app.state.facade


def get_current_user_id(request: Request) -> int:
    """Read simulated user identity from X-User-Id header (tests) or user_id cookie (browser)."""
    raw = request.headers.get("X-User-Id") or request.cookies.get("user_id") or "1"
    try:
        return int(raw)
    except ValueError:
        return 1


def domain_error_status(exc: DomainError) -> int:
    """Map DomainError subclasses deterministically to HTTP status codes."""
    if isinstance(exc, ValidationError):
        return 400
    if isinstance(exc, UnauthorizedActionError):
        return 403
    if isinstance(exc, NotFoundError):
        return 404
    if isinstance(exc, (BookingConflictError, InvalidStateTransitionError)):
        return 409
    return 400
