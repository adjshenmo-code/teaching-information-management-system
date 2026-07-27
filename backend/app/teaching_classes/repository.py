from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.courses.models import Course
from app.teachers.models import Teacher
from app.teaching_classes.models import TeachingClass


def list_admin_classes(db: Session, page: int, page_size: int):
    stmt = (
        select(TeachingClass, Course.name, Course.course_code, Teacher.name)
        .join(Course, Course.id == TeachingClass.course_id)
        .join(Teacher, Teacher.id == TeachingClass.teacher_id)
    )
    total = db.scalar(select(func.count()).select_from(TeachingClass)) or 0
    return db.execute(
        stmt.order_by(TeachingClass.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all(), total


def list_teacher_classes(db: Session, teacher_id):
    return db.execute(
        select(TeachingClass, Course.name, Course.course_code)
        .join(Course, Course.id == TeachingClass.course_id)
        .where(TeachingClass.teacher_id == teacher_id)
        .order_by(TeachingClass.class_code)
    ).all()


def scoped_teacher_class(db: Session, class_id, teacher_id) -> TeachingClass | None:
    return db.scalar(
        select(TeachingClass).where(
            TeachingClass.id == class_id, TeachingClass.teacher_id == teacher_id
        )
    )

