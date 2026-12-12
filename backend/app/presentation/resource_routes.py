"""Resource catalog and filtering routes (Presentation layer)."""

from datetime import date, timedelta

from fastapi import APIRouter, Request

from app.domain.enums import ResourceType
from app.presentation.dependencies import get_current_user_id, get_facade, templates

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
