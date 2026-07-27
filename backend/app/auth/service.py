import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Request
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.audit.actions import LOGIN_FAILED, LOGIN_SUCCESS, LOGOUT
from app.audit.service import record_event
from app.auth.password import hash_password, verify_password
from app.auth.repository import find_user_by_username, get_user_role
from app.core.config import settings
from app.core.errors import AppError
from app.users.models import AuthSession, LoginLog, User


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def authenticate(db: Session, request: Request, username: str, password: str):
    normalized = username.strip().lower()
    user = find_user_by_username(db, normalized)
    now = utcnow()
    locked = bool(user and user.locked_until and user.locked_until.replace(tzinfo=timezone.utc) > now)
    valid = bool(user and user.status == "ACTIVE" and not locked and verify_password(user.password_hash, password))
    if not valid:
        if user and not locked:
            user.failed_login_count += 1
            if user.failed_login_count >= settings.login_max_failures:
                user.locked_until = now + timedelta(minutes=settings.login_lock_minutes)
        db.add(
            LoginLog(
                request_id=request.state.request_id,
                user_id=user.id if user else None,
                username_attempt=normalized[:64],
                result="LOCKED" if locked else "FAILURE",
                failure_code="INVALID_CREDENTIALS",
                client_ip=request.client.host if request.client else None,
                user_agent=request.headers.get("user-agent", "")[:512],
            )
        )
        record_event(
            db,
            request,
            action=LOGIN_FAILED,
            actor_user_id=user.id if user else None,
            result="FAILURE",
            status_code=401,
        )
        db.commit()
        raise AppError("INVALID_CREDENTIALS", "用户名或密码错误", 401)

    user.failed_login_count = 0
    user.locked_until = None
    user.last_login_at = now
    raw_token = secrets.token_urlsafe(48)
    csrf_token = secrets.token_urlsafe(32)
    session = AuthSession(
        user_id=user.id,
        token_hash=digest(raw_token),
        csrf_token_hash=digest(csrf_token),
        session_version=user.session_version,
        expires_at=now + timedelta(minutes=settings.session_ttl_minutes),
        client_ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent", "")[:512],
    )
    db.add(session)
    role = get_user_role(db, user.id)
    db.add(
        LoginLog(
            request_id=request.state.request_id,
            user_id=user.id,
            username_attempt=normalized,
            result="SUCCESS",
            client_ip=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent", "")[:512],
        )
    )
    record_event(
        db,
        request,
        action=LOGIN_SUCCESS,
        actor_user_id=user.id,
        actor_role=role,
        target_type="session",
    )
    db.commit()
    return user, role, raw_token, csrf_token


def change_password(db: Session, request: Request, user: User, old_password: str, new_password: str):
    if not verify_password(user.password_hash, old_password):
        raise AppError("INVALID_PASSWORD", "当前密码不正确", 400)
    if old_password == new_password:
        raise AppError("PASSWORD_REUSED", "新密码不能与当前密码相同", 400)
    user.password_hash = hash_password(new_password)
    user.password_changed_at = utcnow()
    user.must_change_password = False
    user.session_version += 1
    db.execute(
        update(AuthSession)
        .where(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=utcnow(), revoked_reason="PASSWORD_CHANGED")
    )
    record_event(
        db,
        request,
        action="CHANGE_PASSWORD",
        actor_user_id=user.id,
        target_type="user",
        target_id=user.id,
    )
    db.commit()


def logout(db: Session, request: Request, session: AuthSession, role: str) -> None:
    session.revoked_at = utcnow()
    session.revoked_reason = "LOGOUT"
    record_event(
        db,
        request,
        action=LOGOUT,
        actor_user_id=session.user_id,
        actor_role=role,
        target_type="session",
        target_id=session.id,
    )
    db.commit()

