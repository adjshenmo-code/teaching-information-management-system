from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.audit.actions import VIEW_GRADES, VIEW_GRADE_HISTORY
from app.audit.service import record_event
from app.auth.dependencies import Principal, require_roles
from app.core.errors import AppError
from app.core.responses import ok, page
from app.database.session import get_db
from app.grades.models import Grade, GradeHistory
from app.grades.repository import all_grade_rows, class_grade_rows, student_grade_rows
from app.grades.schemas import GradeCreate, GradeStatusChange, GradeUpdate
from app.grades.service import change_grade_status, create_grade, teacher_owned_class, update_grade
from app.students.service import current_student
from app.teachers.service import current_teacher

router = APIRouter(tags=["grades"])


def grade_json(grade, student=None, teaching_class=None, course=None):
    data = {
        "id": str(grade.id),
        "student_id": str(grade.student_id),
        "teaching_class_id": str(grade.teaching_class_id),
        "usual_score": str(grade.usual_score),
        "exam_score": str(grade.exam_score),
        "final_score": str(grade.final_score),
        "status": grade.status,
        "version": grade.version,
        "updated_at": grade.updated_at,
    }
    if student:
        data.update({"student_no": student.student_no, "student_name": student.name})
    if teaching_class:
        data["class_code"] = teaching_class.class_code
    if course:
        data.update({"course_code": course.course_code, "course_name": course.name})
    return data


@router.get("/admin/grades")
def admin_grades(
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("SYSTEM_ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
    page_number: int = Query(1, alias="page", ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    rows, total = all_grade_rows(db, page_number, page_size)
    record_event(
        db,
        request,
        action=VIEW_GRADES,
        actor_user_id=principal.user.id,
        actor_role=principal.role,
        new_data={"result_count": len(rows)},
    )
    db.commit()
    return page(
        [grade_json(*row) for row in rows],
        total,
        page_number,
        page_size,
        request.state.request_id,
    )


@router.post("/admin/grades/{grade_id}/lock")
def lock_grade(
    grade_id: UUID,
    payload: GradeStatusChange,
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("SYSTEM_ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
):
    grade = db.get(Grade, grade_id)
    if not grade:
        raise AppError("NOT_FOUND", "成绩不存在", 404)
    if grade.version != payload.version:
        raise AppError("VERSION_CONFLICT", "数据已更新，请刷新后重试", 409)
    change_grade_status(db, request, grade, "LOCKED", principal, payload.reason)
    return ok({"message": "成绩已锁定"}, request.state.request_id)


@router.get("/teacher/me/classes/{class_id}/grades")
def teacher_grades(
    class_id: UUID,
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("TEACHER"))],
    db: Annotated[Session, Depends(get_db)],
):
    teacher = current_teacher(db, principal.user.id)
    teacher_owned_class(db, class_id, teacher.id, request, principal)
    rows = class_grade_rows(db, class_id)
    record_event(
        db,
        request,
        action=VIEW_GRADES,
        actor_user_id=principal.user.id,
        actor_role=principal.role,
        target_type="teaching_class",
        target_id=class_id,
        new_data={"result_count": len(rows)},
    )
    db.commit()
    return ok([grade_json(grade, student) for grade, student in rows], request.state.request_id)


@router.post("/teacher/me/classes/{class_id}/grades", status_code=status.HTTP_201_CREATED)
def add_grade(
    class_id: UUID,
    payload: GradeCreate,
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("TEACHER"))],
    db: Annotated[Session, Depends(get_db)],
):
    teacher = current_teacher(db, principal.user.id)
    grade = create_grade(db, request, class_id, payload, principal, teacher.id)
    return ok(grade_json(grade), request.state.request_id)


@router.patch("/teacher/me/classes/{class_id}/grades/{grade_id}")
def edit_grade(
    class_id: UUID,
    grade_id: UUID,
    payload: GradeUpdate,
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("TEACHER"))],
    db: Annotated[Session, Depends(get_db)],
):
    teacher = current_teacher(db, principal.user.id)
    grade = update_grade(db, request, class_id, grade_id, payload, principal, teacher.id)
    return ok(grade_json(grade), request.state.request_id)


@router.post("/teacher/me/classes/{class_id}/grades/{grade_id}/publish")
def publish_grade(
    class_id: UUID,
    grade_id: UUID,
    payload: GradeStatusChange,
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("TEACHER"))],
    db: Annotated[Session, Depends(get_db)],
):
    teacher = current_teacher(db, principal.user.id)
    teacher_owned_class(db, class_id, teacher.id, request, principal)
    grade = db.scalar(
        select(Grade).where(Grade.id == grade_id, Grade.teaching_class_id == class_id)
    )
    if not grade:
        raise AppError("FORBIDDEN", "无权执行此操作", 403)
    if grade.version != payload.version:
        raise AppError("VERSION_CONFLICT", "数据已更新，请刷新后重试", 409)
    change_grade_status(db, request, grade, "PUBLISHED", principal, payload.reason)
    return ok({"message": "成绩已发布"}, request.state.request_id)


@router.get("/teacher/me/classes/{class_id}/grades/{grade_id}/history")
def grade_history(
    class_id: UUID,
    grade_id: UUID,
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("TEACHER"))],
    db: Annotated[Session, Depends(get_db)],
):
    teacher = current_teacher(db, principal.user.id)
    teacher_owned_class(db, class_id, teacher.id, request, principal)
    grade = db.scalar(
        select(Grade).where(Grade.id == grade_id, Grade.teaching_class_id == class_id)
    )
    if not grade:
        raise AppError("FORBIDDEN", "无权执行此操作", 403)
    rows = db.scalars(
        select(GradeHistory)
        .where(GradeHistory.grade_id == grade_id)
        .order_by(GradeHistory.created_at.desc())
    ).all()
    record_event(
        db,
        request,
        action=VIEW_GRADE_HISTORY,
        actor_user_id=principal.user.id,
        actor_role=principal.role,
        target_type="grade",
        target_id=grade_id,
    )
    db.commit()
    return ok(
        [
            {
                "id": str(row.id),
                "from_version": row.from_version,
                "to_version": row.to_version,
                "old_final_score": str(row.old_final_score),
                "new_final_score": str(row.new_final_score),
                "reason": row.reason,
                "created_at": row.created_at,
            }
            for row in rows
        ],
        request.state.request_id,
    )


@router.get("/student/me/grades")
def my_grades(
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("STUDENT"))],
    db: Annotated[Session, Depends(get_db)],
):
    student = current_student(db, principal.user.id)
    rows = student_grade_rows(db, student.id)
    record_event(
        db,
        request,
        action=VIEW_GRADES,
        actor_user_id=principal.user.id,
        actor_role=principal.role,
        target_type="student",
        target_id=student.id,
        new_data={"result_count": len(rows)},
    )
    db.commit()
    return ok(
        [grade_json(grade, teaching_class=tc, course=course) for grade, tc, course in rows],
        request.state.request_id,
    )
