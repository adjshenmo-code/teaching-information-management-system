from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.courses.models import Course
from app.grades.models import Grade
from app.students.models import Student
from app.teaching_classes.models import TeachingClass


def class_grade_rows(db: Session, class_id):
    return db.execute(
        select(Grade, Student)
        .join(Student, Student.id == Grade.student_id)
        .where(Grade.teaching_class_id == class_id)
        .order_by(Student.student_no)
    ).all()


def all_grade_rows(db: Session, page: int, page_size: int):
    stmt = (
        select(Grade, Student, TeachingClass, Course)
        .join(Student, Student.id == Grade.student_id)
        .join(TeachingClass, TeachingClass.id == Grade.teaching_class_id)
        .join(Course, Course.id == TeachingClass.course_id)
    )
    total = db.scalar(select(func.count()).select_from(Grade)) or 0
    return db.execute(
        stmt.order_by(Grade.updated_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all(), total


def student_grade_rows(db: Session, student_id):
    return db.execute(
        select(Grade, TeachingClass, Course)
        .join(TeachingClass, TeachingClass.id == Grade.teaching_class_id)
        .join(Course, Course.id == TeachingClass.course_id)
        .where(Grade.student_id == student_id, Grade.status.in_(["PUBLISHED", "LOCKED"]))
        .order_by(Course.course_code)
    ).all()

