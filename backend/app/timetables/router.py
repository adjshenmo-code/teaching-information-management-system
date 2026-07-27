from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.auth.dependencies import Principal, require_roles
from app.core.responses import ok
from app.database.session import get_db
from app.students.service import current_student
from app.teachers.service import current_teacher
from app.timetables.service import get_timetable

router = APIRouter(tags=["timetables"])


@router.get("/admin/timetable")
def admin_timetable(
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("SYSTEM_ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
):
    return ok(get_timetable(db, request, principal), request.state.request_id)


@router.get("/teacher/me/timetable")
def teacher_timetable(
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("TEACHER"))],
    db: Annotated[Session, Depends(get_db)],
):
    teacher = current_teacher(db, principal.user.id)
    return ok(
        get_timetable(db, request, principal, teacher_id=teacher.id), request.state.request_id
    )


@router.get("/student/me/timetable")
def student_timetable(
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("STUDENT"))],
    db: Annotated[Session, Depends(get_db)],
):
    student = current_student(db, principal.user.id)
    return ok(
        get_timetable(db, request, principal, student_id=student.id), request.state.request_id
    )

