from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import Principal, require_roles
from app.audit.service import record_access_denied
from app.core.errors import AppError
from app.core.responses import ok, page
from app.database.session import get_db
from app.enrollments.models import Enrollment
from app.students.models import Student
from app.teachers.service import current_teacher
from app.teaching_classes.models import TeachingClass
from app.teaching_classes.repository import list_admin_classes, list_teacher_classes, scoped_teacher_class
from app.teaching_classes.schemas import EnrollmentBatchIn, TeachingClassIn
from app.teaching_classes.service import create_class, enroll_students

router = APIRouter(tags=["teaching-classes"])


@router.get("/admin/teaching-classes")
def admin_classes(
    request: Request,
    _principal: Annotated[Principal, Depends(require_roles("SYSTEM_ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
    page_number: int = Query(1, alias="page", ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    rows, total = list_admin_classes(db, page_number, page_size)
    data = [
        {
            "id": str(item.id),
            "class_code": item.class_code,
            "course_name": course_name,
            "course_code": course_code,
            "teacher_name": teacher_name,
            "academic_year": item.academic_year,
            "semester": item.semester,
            "status": item.status,
        }
        for item, course_name, course_code, teacher_name in rows
    ]
    return page(data, total, page_number, page_size, request.state.request_id)


@router.post("/admin/teaching-classes", status_code=status.HTTP_201_CREATED)
def add_class(
    payload: TeachingClassIn,
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("SYSTEM_ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
):
    item = create_class(db, request, payload, principal.user.id)
    return ok({"id": str(item.id), "class_code": item.class_code}, request.state.request_id)


@router.post("/admin/teaching-classes/{class_id}/students")
def assign_students(
    class_id: UUID,
    payload: EnrollmentBatchIn,
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("SYSTEM_ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
):
    item = db.get(TeachingClass, class_id)
    if not item:
        raise AppError("NOT_FOUND", "教学班不存在", 404)
    enroll_students(db, request, item, payload.student_ids, principal.user.id)
    return ok({"message": "学生分配已更新"}, request.state.request_id)


@router.get("/teacher/me/classes")
def my_classes(
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("TEACHER"))],
    db: Annotated[Session, Depends(get_db)],
):
    teacher = current_teacher(db, principal.user.id)
    rows = list_teacher_classes(db, teacher.id)
    return ok(
        [
            {
                "id": str(item.id),
                "class_code": item.class_code,
                "course_name": course_name,
                "course_code": course_code,
                "academic_year": item.academic_year,
                "semester": item.semester,
            }
            for item, course_name, course_code in rows
        ],
        request.state.request_id,
    )


@router.get("/teacher/me/classes/{class_id}/students")
def class_students(
    class_id: UUID,
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("TEACHER"))],
    db: Annotated[Session, Depends(get_db)],
):
    teacher = current_teacher(db, principal.user.id)
    if not scoped_teacher_class(db, class_id, teacher.id):
        record_access_denied(
            db,
            request,
            principal,
            target_type="teaching_class",
            target_id=class_id,
        )
        raise AppError("FORBIDDEN", "无权执行此操作", 403)
    rows = db.execute(
        select(Student)
        .join(Enrollment, Enrollment.student_id == Student.id)
        .where(Enrollment.teaching_class_id == class_id, Enrollment.status == "ACTIVE")
        .order_by(Student.student_no)
    ).scalars().all()
    return ok(
        [
            {
                "id": str(student.id),
                "student_no": student.student_no,
                "name": student.name,
                "major": student.major,
            }
            for student in rows
        ],
        request.state.request_id,
    )
