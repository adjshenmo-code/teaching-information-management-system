from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.dependencies import Principal, require_roles
from app.core.responses import ok
from app.courses.models import Course
from app.database.session import get_db
from app.enrollments.models import Enrollment
from app.grades.models import Grade
from app.imports.models import ImportJob
from app.students.models import Student
from app.students.service import current_student
from app.teachers.models import Teacher
from app.teachers.service import current_teacher
from app.teaching_classes.models import TeachingClass
from app.teaching_evaluations.models import TeachingEvaluation
from app.timetables.models import TimetableEntry
from app.users.models import User

router = APIRouter(tags=["dashboard"])


@router.get("/admin/dashboard/summary")
def admin_summary(
    request: Request,
    _principal: Annotated[Principal, Depends(require_roles("SYSTEM_ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
):
    counts = {
        "users": db.scalar(select(func.count()).select_from(User)) or 0,
        "teachers": db.scalar(select(func.count()).select_from(Teacher)) or 0,
        "students": db.scalar(select(func.count()).select_from(Student)) or 0,
        "courses": db.scalar(select(func.count()).select_from(Course)) or 0,
        "teaching_classes": db.scalar(select(func.count()).select_from(TeachingClass)) or 0,
        "timetable_entries": db.scalar(select(func.count()).select_from(TimetableEntry)) or 0,
        "pending_imports": db.scalar(
            select(func.count()).select_from(ImportJob).where(ImportJob.status.in_(["INVALID", "READY"]))
        )
        or 0,
        "evaluations": db.scalar(select(func.count()).select_from(TeachingEvaluation)) or 0,
    }
    return ok(counts, request.state.request_id)


@router.get("/teacher/dashboard/summary")
def teacher_summary(
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("TEACHER"))],
    db: Annotated[Session, Depends(get_db)],
):
    teacher = current_teacher(db, principal.user.id)
    class_ids = select(TeachingClass.id).where(TeachingClass.teacher_id == teacher.id)
    data = {
        "classes": db.scalar(
            select(func.count()).select_from(TeachingClass).where(TeachingClass.teacher_id == teacher.id)
        )
        or 0,
        "students": db.scalar(
            select(func.count())
            .select_from(Enrollment)
            .where(Enrollment.teaching_class_id.in_(class_ids), Enrollment.status == "ACTIVE")
        )
        or 0,
        "draft_grades": db.scalar(
            select(func.count())
            .select_from(Grade)
            .where(Grade.teaching_class_id.in_(class_ids), Grade.status == "DRAFT")
        )
        or 0,
    }
    return ok(data, request.state.request_id)


@router.get("/student/dashboard/summary")
def student_summary(
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("STUDENT"))],
    db: Annotated[Session, Depends(get_db)],
):
    student = current_student(db, principal.user.id)
    data = {
        "courses": db.scalar(
            select(func.count())
            .select_from(Enrollment)
            .where(Enrollment.student_id == student.id, Enrollment.status == "ACTIVE")
        )
        or 0,
        "published_grades": db.scalar(
            select(func.count())
            .select_from(Grade)
            .where(Grade.student_id == student.id, Grade.status.in_(["PUBLISHED", "LOCKED"]))
        )
        or 0,
        "submitted_evaluations": db.scalar(
            select(func.count())
            .select_from(TeachingEvaluation)
            .where(
                TeachingEvaluation.student_id == student.id,
                TeachingEvaluation.status.in_(["SUBMITTED", "LOCKED"]),
            )
        )
        or 0,
    }
    return ok(data, request.state.request_id)

