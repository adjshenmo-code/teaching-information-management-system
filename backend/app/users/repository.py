from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.students.models import Student
from app.teachers.models import Teacher
from app.users.models import Role, User, UserRole


def list_users(
    db: Session, *, page: int, page_size: int, role: str | None = None, keyword: str | None = None
):
    stmt = (
        select(
            User,
            Role.code,
            Student.id,
            Student.name,
            Student.student_no,
            Teacher.id,
            Teacher.name,
            Teacher.employee_no,
        )
        .join(UserRole, UserRole.user_id == User.id)
        .join(Role, Role.id == UserRole.role_id)
        .outerjoin(Student, Student.user_id == User.id)
        .outerjoin(Teacher, Teacher.user_id == User.id)
    )
    count_stmt = (
        select(func.count())
        .select_from(User)
        .join(UserRole, UserRole.user_id == User.id)
        .join(Role, Role.id == UserRole.role_id)
    )
    if role:
        stmt = stmt.where(Role.code == role)
        count_stmt = count_stmt.where(Role.code == role)
    if keyword:
        pattern = f"%{keyword.strip()}%"
        clause = or_(
            User.username.ilike(pattern),
            Student.name.ilike(pattern),
            Student.student_no.ilike(pattern),
            Teacher.name.ilike(pattern),
            Teacher.employee_no.ilike(pattern),
        )
        stmt = stmt.where(clause)
        count_stmt = (
            count_stmt.outerjoin(Student, Student.user_id == User.id)
            .outerjoin(Teacher, Teacher.user_id == User.id)
            .where(clause)
        )
    total = db.scalar(count_stmt) or 0
    rows = db.execute(
        stmt.order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return rows, total


def role_id(db: Session, code: str) -> int:
    value = db.scalar(select(Role.id).where(Role.code == code))
    if value is None:
        raise RuntimeError(f"Missing seeded role {code}")
    return value
