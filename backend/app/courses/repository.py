from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.courses.models import Course


def list_courses(db: Session, page: int, page_size: int, keyword: str | None = None):
    stmt = select(Course)
    count_stmt = select(func.count()).select_from(Course)
    if keyword:
        pattern = f"%{keyword.strip()}%"
        stmt = stmt.where(Course.name.ilike(pattern) | Course.course_code.ilike(pattern))
        count_stmt = count_stmt.where(Course.name.ilike(pattern) | Course.course_code.ilike(pattern))
    total = db.scalar(count_stmt) or 0
    rows = db.scalars(
        stmt.order_by(Course.course_code).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return rows, total

