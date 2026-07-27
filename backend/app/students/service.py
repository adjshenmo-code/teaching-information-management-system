from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.students.models import Student
from app.students.repository import by_user_id


def current_student(db: Session, user_id) -> Student:
    student = by_user_id(db, user_id)
    if not student:
        raise AppError("STUDENT_PROFILE_MISSING", "学生档案不存在", 403)
    return student

