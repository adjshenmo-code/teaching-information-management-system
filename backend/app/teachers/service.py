from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.teachers.models import Teacher
from app.teachers.repository import by_user_id


def current_teacher(db: Session, user_id) -> Teacher:
    teacher = by_user_id(db, user_id)
    if not teacher:
        raise AppError("TEACHER_PROFILE_MISSING", "教师档案不存在", 403)
    return teacher

