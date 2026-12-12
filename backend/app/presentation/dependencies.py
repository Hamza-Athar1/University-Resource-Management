"""Shared presentation helpers for signed sessions, simulated headers, templates, and HTTP error codes."""

from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates

from app.application.booking_facade import BookingFacade
from app.domain.auth import verify_signed_token
from app.domain.exceptions import (
    AuthenticationError,
    BookingConflictError,
    DomainError,
    InvalidStateTransitionError,
    NotFoundError,
    UnauthorizedActionError,
    ValidationError,
)

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
SESSION_SECRET = "urbs-bahria-fall2026-session-secret"


def get_facade(request: Request) -> BookingFacade:
    """Return the BookingFacade wired in main.py (composition root)."""
    return request.app.state.facade


def get_current_user_id(request: Request) -> int:
    """Resolve active user from X-User-Id header (tests), signed session_token cookie, or user_id cookie."""
    header_uid = request.headers.get("X-User-Id")
    if header_uid:
        try:
            return int(header_uid)
        except ValueError:
            return 1

    signed = request.cookies.get("session_token")
    if signed:
        verified = verify_signed_token(signed, SESSION_SECRET)
        if verified is not None:
            return verified

    raw_cookie = request.cookies.get("user_id")
    if raw_cookie:
        try:
            return int(raw_cookie)
        except ValueError:
            return 1
    return 1


def domain_error_status(exc: DomainError) -> int:
    """Map DomainError subclasses deterministically to HTTP status codes."""
    if isinstance(exc, ValidationError):
        return 400
    if isinstance(exc, AuthenticationError):
        return 401
    if isinstance(exc, UnauthorizedActionError):
        return 403
    if isinstance(exc, NotFoundError):
        return 404
    if isinstance(exc, (BookingConflictError, InvalidStateTransitionError)):
        return 409
    return 400
