"""Composition root wiring all layers and exposing create_app(db_path).

Run locally with: uvicorn app.main:create_app --factory --reload
Tests call create_app(str(tmp_path / "test.db")) so urms.db is never touched.
"""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.application.booking_facade import BookingFacade
from app.application.email_observer import EmailNotificationObserver
from app.application.notification_observer import DatabaseNotificationObserver
from app.domain.enums import ResourceType
from app.domain.exceptions import DomainError
from app.domain.observer import BookingEventSubject
from app.domain.priority_strategy import FacultyFirstPriorityStrategy
from app.domain.resource_factory import ResourceFactoryRegistry
from app.infrastructure.booking_repository import BookingRepository
from app.infrastructure.database import DatabaseConnection
from app.infrastructure.notification_repository import NotificationRepository
from app.infrastructure.resource_repository import ResourceRepository
from app.infrastructure.user_repository import UserRepository
from app.presentation import auth_routes, booking_routes, notification_routes, resource_routes
from app.presentation.dependencies import domain_error_status


def _seed_demo_resources(resource_repo: ResourceRepository) -> None:
    """Seed the three demo resources exclusively through ResourceFactoryRegistry."""
    if resource_repo.list_all():
        return
    starter_specs = [
        (ResourceType.CLASSROOM, "Room 101", "Block B, 1st Floor", 40, "Whiteboard & AC"),
        (ResourceType.LABORATORY, "CS Lab 1", "Block A, Ground Floor", 30, "30 Windows PCs"),
        (ResourceType.PROJECTOR, "Epson Projector 1", "AV Equipment Desk", 1, "4000 Lumens HDMI"),
    ]
    for resource_type, name, location, capacity, metadata in starter_specs:
        creator = ResourceFactoryRegistry.get_creator(resource_type)
        resource = creator.create_resource(None, name, location, capacity, metadata)
        resource_repo.create(resource)


def create_app(db_path: str = "urms.db") -> FastAPI:
    """Build and wire a complete FastAPI app bound to db_path."""
    db = DatabaseConnection(db_path)
    db.init_schema()
    db.seed_demo_users()

    user_repo = UserRepository(db)
    resource_repo = ResourceRepository(db)
    booking_repo = BookingRepository(db)
    notification_repo = NotificationRepository(db)
    _seed_demo_resources(resource_repo)

    subject = BookingEventSubject()
    subject.attach(DatabaseNotificationObserver(notification_repo))
    email_observer = EmailNotificationObserver(user_repo)
    subject.attach(email_observer)

    facade = BookingFacade(
        user_repo,
        resource_repo,
        booking_repo,
        notification_repo,
        subject,
        priority_strategy=FacultyFirstPriorityStrategy(),
    )

    app = FastAPI(title="University Resource Booking System (URBS)")
    app.state.db = db
    app.state.facade = facade
    app.state.email_observer = email_observer

    # Global DomainError handler applies ONLY to non-HTML/JSON paths; HTML routes catch locally.
    @app.exception_handler(DomainError)
    async def handle_non_html_domain_error(request: Request, exc: DomainError):
        status_code = domain_error_status(exc)
        if request.url.path.startswith("/api/") or "application/json" in request.headers.get(
            "accept", ""
        ):
            return JSONResponse(status_code=status_code, content={"detail": str(exc)})
        return JSONResponse(status_code=status_code, content={"detail": str(exc)})

    app.include_router(auth_routes.router)
    app.include_router(resource_routes.router)
    app.include_router(booking_routes.router)
    app.include_router(notification_routes.router)

    static_dir = Path(__file__).resolve().parent / "presentation" / "static"
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    return app
