from fastapi import Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.service import record_event
from app.core.errors import AppError
from app.courses.models import Course
from app.courses.schemas import CourseIn


def create_course(db: Session, request: Request, payload: CourseIn, actor_id):
    course = Course(**payload.model_dump())
    course.course_code = course.course_code.strip().upper()
    course.name = course.name.strip()
    try:
        db.add(course)
        db.flush()
        record_event(
            db,
            request,
            action="CREATE_COURSE",
            actor_user_id=actor_id,
            actor_role="SYSTEM_ADMIN",
            target_type="course",
            target_id=course.id,
            new_data={"course_code": course.course_code, "name": course.name},
            status_code=201,
        )
        db.commit()
        db.refresh(course)
        return course
    except IntegrityError as exc:
        db.rollback()
        raise AppError("DUPLICATE_COURSE", "课程编号已存在", 409) from exc

