"""Simulated demo role switching routes (Presentation layer; real auth is out of scope)."""

from datetime import date, timedelta

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse

from app.domain.exceptions import DomainError
from app.presentation.dependencies import domain_error_status, get_facade, templates

router = APIRouter()


@router.post("/login")
def switch_demo_user(request: Request, user_id: int = Form(...)):
    facade = get_facade(request)
    try:
        facade.get_user(user_id)
    except DomainError as exc:
        return templates.TemplateResponse(
            request=request,
            name="resources.html",
            context={
                "current_user": facade.list_users()[0],
                "users": facade.list_users(),
                "resources": facade.list_resources(),
                "selected_type": "",
                "default_date": (date.today() + timedelta(days=1)).isoformat(),
                "msg": None,
                "error": str(exc),
            },
            status_code=domain_error_status(exc),
        )

    response = RedirectResponse(url="/", status_code=303)
    response.set_cookie(key="user_id", value=str(user_id), httponly=True)
    return response
