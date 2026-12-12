"""Resource catalog, filtering, and Admin Add/Edit routes (Presentation layer)."""

from datetime import date, timedelta
from urllib.parse import quote_plus

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse

from app.domain.enums import ResourceType
from app.domain.exceptions import DomainError, ValidationError
from app.presentation.dependencies import (
    domain_error_status,
    get_current_user_id,
    get_facade,
    templates,
)

router = APIRouter()


@router.get("/")
def list_resources(
    request: Request,
    resource_type: str | None = None,
    msg: str | None = None,
):
    facade = get_facade(request)
    current_user = facade.get_user(get_current_user_id(request))
    selected_enum = ResourceType(resource_type) if resource_type else None
    resources = facade.list_resources(selected_enum)
    return templates.TemplateResponse(
        request=request,
        name="resources.html",
        context={
            "current_user": current_user,
            "users": facade.list_users(),
            "resources": resources,
            "selected_type": resource_type or "",
            "default_date": (date.today() + timedelta(days=1)).isoformat(),
            "msg": msg,
            "error": None,
        },
    )


@router.post("/resources")
def add_resource(
    request: Request,
    resource_type: str = Form(...),
    name: str = Form(...),
    location: str = Form(...),
    capacity: int = Form(...),
    metadata: str = Form(default=""),
):
    facade = get_facade(request)
    current_user = facade.get_user(get_current_user_id(request))
    try:
        try:
            parsed_type = ResourceType(resource_type)
        except ValueError as exc:
            raise ValidationError(f"Unsupported resource type: {resource_type}") from exc

        created = facade.create_resource(
            admin_user_id=current_user.id,
            resource_type=parsed_type,
            name=name,
            location=location,
            capacity=capacity,
            metadata=metadata,
        )
        flash = quote_plus(f"Resource '{created.name}' added via Factory Method.")
        return RedirectResponse(url=f"/?msg={flash}", status_code=303)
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


@router.post("/resources/{resource_id}/edit")
def edit_resource(
    request: Request,
    resource_id: int,
    name: str = Form(...),
    location: str = Form(...),
    capacity: int = Form(...),
    metadata: str = Form(default=""),
):
    facade = get_facade(request)
    current_user = facade.get_user(get_current_user_id(request))
    try:
        updated = facade.update_resource(
            admin_user_id=current_user.id,
            resource_id=resource_id,
            name=name,
            location=location,
            capacity=capacity,
            metadata=metadata,
        )
        flash = quote_plus(f"Resource '{updated.name}' updated.")
        return RedirectResponse(url=f"/?msg={flash}", status_code=303)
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
