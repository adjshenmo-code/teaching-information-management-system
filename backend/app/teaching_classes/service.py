from fastapi import Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.service import record_event
from app.core.errors import AppError
from app.courses.models import Course
from app.enrollments.models import Enrollment
from app.students.models import Student
from app.teachers.models import Teacher
from app.teaching_classes.models import TeachingClass
from app.teaching_classes.schemas import TeachingClassIn


def create_class(db: Session, request: Request, payload: TeachingClassIn, actor_id):
    if not db.get(Course, payload.course_id) or not db.get(Teacher, payload.teacher_id):
        raise AppError("INVALID_REFERENCE", "课程或教师不存在", 422)
    teaching_class = TeachingClass(**payload.model_dump())
    try:
        db.add(teaching_class)
        db.flush()
        record_event(
            db,
            request,
            action="CREATE_TEACHING_CLASS",
            actor_user_id=actor_id,
            actor_role="SYSTEM_ADMIN",
            target_type="teaching_class",
            target_id=teaching_class.id,
            status_code=201,
        )
        db.commit()
        db.refresh(teaching_class)
        return teaching_class
    except IntegrityError as exc:
        db.rollback()
        raise AppError("DUPLICATE_CLASS", "同一学期教学班编号已存在", 409) from exc


def enroll_students(db: Session, request: Request, teaching_class: TeachingClass, student_ids, actor_id):
    unique_ids = set(student_ids)
    students = db.query(Student).filter(Student.id.in_(unique_ids)).all()
    if len(students) != len(unique_ids):
        raise AppError("INVALID_STUDENT", "部分学生不存在", 422)
    try:
        for student_id in unique_ids:
            row = (
                db.query(Enrollment)
                .filter(
                    Enrollment.student_id == student_id,
                    Enrollment.teaching_class_id == teaching_class.id,
                )
                .one_or_none()
            )
            if row:
                row.status = "ACTIVE"
                row.ended_at = None
            else:
                db.add(
                    Enrollment(
                        student_id=student_id,
                        teaching_class_id=teaching_class.id,
                        created_by=actor_id,
                    )
                )
        record_event(
            db,
            request,
            action="ASSIGN_STUDENTS",
            actor_user_id=actor_id,
            actor_role="SYSTEM_ADMIN",
            target_type="teaching_class",
            target_id=teaching_class.id,
            new_data={"student_count": len(unique_ids)},
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError("ENROLLMENT_CONFLICT", "学生分配发生冲突", 409) from exc

