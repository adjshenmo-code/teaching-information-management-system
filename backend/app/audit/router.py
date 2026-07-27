from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.audit.repository import list_logs
from app.audit.schemas import AuditLogOut
from app.auth.dependencies import Principal, require_roles
from app.core.responses import page
from app.database.session import get_db

router = APIRouter(prefix="/admin/audit-logs", tags=["audit"])


@router.get("")
def get_audit_logs(
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("SYSTEM_ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
    page_number: int = Query(1, alias="page", ge=1),
    page_size: int = Query(20, ge=1, le=100),
    action: str | None = None,
):
    rows, total = list_logs(db, page=page_number, page_size=page_size, action=action)
    return page(
        [AuditLogOut.model_validate(row).model_dump(mode="json") for row in rows],
        total,
        page_number,
        page_size,
        request.state.request_id,
    )

