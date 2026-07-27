from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.auth.dependencies import Principal, get_principal
from app.auth.schemas import ChangePasswordIn, LoginIn
from app.auth.service import authenticate, change_password, logout
from app.core.config import settings
from app.core.responses import ok
from app.database.session import get_db

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login")
def login(payload: LoginIn, request: Request, response: Response, db: Annotated[Session, Depends(get_db)]):
    user, role, raw_token, csrf_token = authenticate(
        db, request, payload.username, payload.password
    )
    response.set_cookie(
        "campus_session",
        raw_token,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        max_age=settings.session_ttl_minutes * 60,
        path="/",
    )
    response.set_cookie(
        "campus_csrf",
        csrf_token,
        httponly=False,
        secure=settings.session_cookie_secure,
        samesite="lax",
        max_age=settings.session_ttl_minutes * 60,
        path="/",
    )
    return ok(
        {
            "id": str(user.id),
            "username": user.username,
            "role": role,
            "must_change_password": user.must_change_password,
        },
        request.state.request_id,
    )


@router.get("/me")
def me(request: Request, principal: Annotated[Principal, Depends(get_principal)]):
    return ok(
        {
            "id": str(principal.user.id),
            "username": principal.user.username,
            "role": principal.role,
            "must_change_password": principal.user.must_change_password,
        },
        request.state.request_id,
    )


@router.post("/change-password")
def change_my_password(
    payload: ChangePasswordIn,
    request: Request,
    response: Response,
    principal: Annotated[Principal, Depends(get_principal)],
    db: Annotated[Session, Depends(get_db)],
):
    change_password(db, request, principal.user, payload.old_password, payload.new_password)
    response.delete_cookie("campus_session", path="/")
    response.delete_cookie("campus_csrf", path="/")
    return ok({"message": "密码已修改，请重新登录"}, request.state.request_id)


@router.post("/logout")
def end_session(
    request: Request,
    response: Response,
    principal: Annotated[Principal, Depends(get_principal)],
    db: Annotated[Session, Depends(get_db)],
):
    logout(db, request, principal.session, principal.role)
    response.delete_cookie("campus_session", path="/")
    response.delete_cookie("campus_csrf", path="/")
    return ok({"message": "已安全退出"}, request.state.request_id)

