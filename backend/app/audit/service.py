from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session

from app.audit.models import AuditLog
from app.audit.sanitizer import sanitize


def record_event(
    db: Session,
    request: Request,
    *,
    action: str,
    actor_user_id=None,
    actor_role: str | None = None,
    target_type: str | None = None,
    target_id: str | None = None,
    result: str = "SUCCESS",
    status_code: int = 200,
    old_data: dict[str, Any] | None = None,
    new_data: dict[str, Any] | None = None,
) -> AuditLog:
    log = AuditLog(
        request_id=request.state.request_id,
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id else None,
        request_method=request.method,
        request_path=request.url.path[:512],
        result=result,
        status_code=status_code,
        old_data=sanitize(old_data) if old_data else None,
        new_data=sanitize(new_data) if new_data else None,
        client_ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent", "")[:512],
    )
    db.add(log)
    return log


def record_access_denied(
    db: Session,
    request: Request,
    principal,
    *,
    target_type: str,
    target_id=None,
) -> None:
    record_event(
        db,
        request,
        action="ACCESS_DENIED",
        actor_user_id=principal.user.id,
        actor_role=principal.role,
        target_type=target_type,
        target_id=target_id,
        result="DENIED",
        status_code=403,
    )
    db.commit()
