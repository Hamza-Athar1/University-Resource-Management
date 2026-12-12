"""Plain chronological notifications route (Presentation layer)."""

from fastapi import APIRouter, Request

from app.presentation.dependencies import get_current_user_id, get_facade, templates

router = APIRouter()


@router.get("/notifications")
def list_notifications(request: Request, msg: str | None = None):
    facade = get_facade(request)
    current_user = facade.get_user(get_current_user_id(request))
    return templates.TemplateResponse(
        request=request,
        name="notifications.html",
        context={
            "current_user": current_user,
            "users": facade.list_users(),
            "notifications": facade.list_notifications(current_user.id),
            "msg": msg,
            "error": None,
        },
    )
