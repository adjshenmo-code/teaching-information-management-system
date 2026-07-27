from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.dependencies import Principal, require_roles
from app.audit.service import record_access_denied
from app.core.errors import AppError
from app.core.responses import ok
from app.database.session import get_db
from app.students.service import current_student
from app.teachers.service import current_teacher
from app.teaching_classes.repository import scoped_teacher_class
from app.teaching_evaluations.models import TeachingEvaluation
from app.teaching_evaluations.repository import student_evaluations
from app.teaching_evaluations.schemas import EvaluationIn, EvaluationUpdate
from app.teaching_evaluations.service import create_evaluation, update_evaluation

router = APIRouter(tags=["teaching-evaluations"])


def evaluation_json(item):
    return {
        "id": str(item.id),
        "teaching_class_id": str(item.teaching_class_id),
        "rating": item.rating,
        "teaching_attitude": item.teaching_attitude,
        "teaching_content": item.teaching_content,
        "teaching_method": item.teaching_method,
        "comment": item.comment,
        "status": item.status,
        "submitted_at": item.submitted_at,
        "updated_at": item.updated_at,
    }


@router.get("/student/me/evaluations")
def my_evaluations(
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("STUDENT"))],
    db: Annotated[Session, Depends(get_db)],
):
    student = current_student(db, principal.user.id)
    return ok(
        [evaluation_json(row) for row in student_evaluations(db, student.id)],
        request.state.request_id,
    )


@router.post("/student/me/evaluations", status_code=status.HTTP_201_CREATED)
def add_evaluation(
    payload: EvaluationIn,
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("STUDENT"))],
    db: Annotated[Session, Depends(get_db)],
):
    student = current_student(db, principal.user.id)
    item = create_evaluation(db, request, payload, principal, student.id)
    return ok(evaluation_json(item), request.state.request_id)


@router.patch("/student/me/evaluations/{evaluation_id}")
def edit_evaluation(
    evaluation_id: UUID,
    payload: EvaluationUpdate,
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("STUDENT"))],
    db: Annotated[Session, Depends(get_db)],
):
    student = current_student(db, principal.user.id)
    item = db.scalar(
        select(TeachingEvaluation).where(
            TeachingEvaluation.id == evaluation_id,
            TeachingEvaluation.student_id == student.id,
        )
    )
    if not item:
        record_access_denied(
            db,
            request,
            principal,
            target_type="teaching_evaluation",
            target_id=evaluation_id,
        )
        raise AppError("FORBIDDEN", "无权执行此操作", 403)
    return ok(
        evaluation_json(update_evaluation(db, request, item, payload, principal)),
        request.state.request_id,
    )


@router.get("/teacher/me/classes/{class_id}/evaluations")
def anonymous_evaluations(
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
        select(
            TeachingEvaluation.rating,
            TeachingEvaluation.teaching_attitude,
            TeachingEvaluation.teaching_content,
            TeachingEvaluation.teaching_method,
            TeachingEvaluation.comment,
            TeachingEvaluation.submitted_at,
        ).where(
            TeachingEvaluation.teaching_class_id == class_id,
            TeachingEvaluation.status.in_(["SUBMITTED", "LOCKED"]),
        )
    ).all()
    return ok(
        [
            {
                "rating": row.rating,
                "teaching_attitude": row.teaching_attitude,
                "teaching_content": row.teaching_content,
                "teaching_method": row.teaching_method,
                "comment": row.comment,
                "submitted_at": row.submitted_at,
            }
            for row in rows
        ],
        request.state.request_id,
    )


@router.get("/admin/evaluations/summary")
def evaluation_summary(
    request: Request,
    _principal: Annotated[Principal, Depends(require_roles("SYSTEM_ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
):
    count, avg_rating = db.execute(
        select(func.count(TeachingEvaluation.id), func.avg(TeachingEvaluation.rating)).where(
            TeachingEvaluation.status.in_(["SUBMITTED", "LOCKED"])
        )
    ).one()
    return ok(
        {"submitted": count, "average_rating": round(float(avg_rating or 0), 2)},
        request.state.request_id,
    )
