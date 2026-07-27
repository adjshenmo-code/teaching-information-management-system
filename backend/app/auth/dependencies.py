import hmac
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Cookie, Depends, Header, Request
from sqlalchemy.orm import Session

from app.audit.actions import ACCESS_DENIED
from app.audit.service import record_event
from app.auth.repository import find_session, get_user_role
from app.auth.service import digest
from app.core.errors import AppError
from app.database.session import get_db
from app.users.models import AuthSession, User


@dataclass
class Principal:
    user: User
    role: str
    session: AuthSession


def get_principal(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    campus_session: Annotated[str | None, Cookie()] = None,
    x_csrf_token: Annotated[str | None, Header()] = None,
) -> Principal:
    if not campus_session:
        raise AppError("UNAUTHENTICATED", "请先登录", 401)
    auth_session = find_session(db, digest(campus_session))
    now = datetime.now(timezone.utc)
    if (
        not auth_session
        or auth_session.revoked_at is not None
        or auth_session.expires_at.replace(tzinfo=timezone.utc) <= now
    ):
        raise AppError("UNAUTHENTICATED", "会话已失效，请重新登录", 401)
    user = db.get(User, auth_session.user_id)
    if not user or user.status != "ACTIVE" or user.session_version != auth_session.session_version:
        raise AppError("UNAUTHENTICATED", "会话已失效，请重新登录", 401)
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        if not x_csrf_token or not hmac.compare_digest(digest(x_csrf_token), auth_session.csrf_token_hash):
            raise AppError("CSRF_VALIDATION_FAILED", "请求安全校验失败", 403)
    role = get_user_role(db, user.id)
    if not role:
        raise AppError("UNAUTHENTICATED", "账号没有有效角色", 401)
    return Principal(user=user, role=role, session=auth_session)


def require_roles(*allowed_roles: str) -> Callable:
    def dependency(
        request: Request,
        db: Annotated[Session, Depends(get_db)],
        principal: Annotated[Principal, Depends(get_principal)],
    ) -> Principal:
        if principal.user.must_change_password and request.url.path not in {
            "/api/v1/auth/me",
            "/api/v1/auth/change-password",
            "/api/v1/auth/logout",
        }:
            raise AppError("PASSWORD_CHANGE_REQUIRED", "首次登录必须修改密码", 403)
        if principal.role not in allowed_roles:
            record_event(
                db,
                request,
                action=ACCESS_DENIED,
                actor_user_id=principal.user.id,
                actor_role=principal.role,
                result="DENIED",
                status_code=403,
            )
            db.commit()
            raise AppError("FORBIDDEN", "无权执行此操作", 403)
        return principal

    return dependency
