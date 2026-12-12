"""Password-authenticated login with HMAC-signed session cookies + quick demo role switcher."""

from datetime import date, timedelta

from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse

from app.domain.auth import sign_user_id
from app.domain.exceptions import DomainError
from app.presentation.dependencies import (
    SESSION_SECRET,
    domain_error_status,
    get_current_user_id,
    get_facade,
    templates,
)

router = APIRouter()


@router.get("/login")
def login_page(request: Request, msg: str | None = None):
    facade = get_facade(request)
    current_user = facade.get_user(get_current_user_id(request))
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "current_user": current_user,
            "users": facade.list_users(),
            "msg": msg,
            "error": None,
        },
    )


@router.post("/login")
def login_or_switch(
    request: Request,
    user_id: int | None = Form(default=None),
    email: str | None = Form(default=None),
    password: str | None = Form(default=None),
):
    facade = get_facade(request)
    try:
        if email is not None:
            user = facade.authenticate(email, password or "")
        elif user_id is not None:
            user = facade.get_user(user_id)
        else:
            user = facade.list_users()[0]
    except DomainError as exc:
        template_name = "login.html" if email is not None else "resources.html"
        ctx = {
            "current_user": facade.list_users()[0],
            "users": facade.list_users(),
            "msg": None,
            "error": str(exc),
        }
        if template_name == "resources.html":
            ctx["resources"] = facade.list_resources()
            ctx["selected_type"] = ""
            ctx["default_date"] = (date.today() + timedelta(days=1)).isoformat()
        return templates.TemplateResponse(
            request=request,
            name=template_name,
            context=ctx,
            status_code=domain_error_status(exc),
        )

    response = RedirectResponse(url="/", status_code=303)
    signed = sign_user_id(user.id, SESSION_SECRET)
    response.set_cookie(key="session_token", value=signed, httponly=True, samesite="lax")
    response.set_cookie(key="user_id", value=str(user.id), httponly=True, samesite="lax")
    return response
