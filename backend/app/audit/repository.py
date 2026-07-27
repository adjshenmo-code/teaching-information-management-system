from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.audit.models import AuditLog


def list_logs(db: Session, *, page: int, page_size: int, action: str | None = None):
    stmt = select(AuditLog)
    count_stmt = select(func.count()).select_from(AuditLog)
    if action:
        stmt = stmt.where(AuditLog.action == action)
        count_stmt = count_stmt.where(AuditLog.action == action)
    total = db.scalar(count_stmt) or 0
    rows = db.scalars(
        stmt.order_by(AuditLog.occurred_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return rows, total

