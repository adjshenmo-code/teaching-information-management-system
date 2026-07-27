from datetime import datetime, timezone

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.actions import SUBMIT_TEACHING_EVALUATION, UPDATE_TEACHING_EVALUATION
from app.audit.service import record_access_denied, record_event
from app.core.errors import AppError
from app.enrollments.models import Enrollment
from app.teaching_classes.models import TeachingClass
from app.teaching_evaluations.models import EvaluationPeriod, TeachingEvaluation
from app.teaching_evaluations.schemas import EvaluationIn, EvaluationUpdate


def active_period(db: Session, teaching_class_id) -> EvaluationPeriod:
    teaching_class = db.get(TeachingClass, teaching_class_id)
    if not teaching_class:
        raise AppError("FORBIDDEN", "无权执行此操作", 403)
    now = datetime.now(timezone.utc)
    period = db.scalar(
        select(EvaluationPeriod).where(
            EvaluationPeriod.academic_year == teaching_class.academic_year,
            EvaluationPeriod.semester == teaching_class.semester,
            EvaluationPeriod.status == "OPEN",
            EvaluationPeriod.opens_at <= now,
            EvaluationPeriod.closes_at >= now,
        )
    )
    if not period:
        raise AppError("EVALUATION_CLOSED", "当前不在评价开放时间内", 409)
    return period


def create_evaluation(db: Session, request: Request, payload: EvaluationIn, principal, student_id):
    enrollment = db.scalar(
        select(Enrollment).where(
            Enrollment.student_id == student_id,
            Enrollment.teaching_class_id == payload.teaching_class_id,
            Enrollment.status == "ACTIVE",
        )
    )
    if not enrollment:
        record_access_denied(
            db,
            request,
            principal,
            target_type="teaching_class",
            target_id=payload.teaching_class_id,
        )
        raise AppError("FORBIDDEN", "只能评价本人真实修读的课程", 403)
    period = active_period(db, payload.teaching_class_id)
    item = TeachingEvaluation(
        evaluation_period_id=period.id,
        student_id=student_id,
        teaching_class_id=payload.teaching_class_id,
        rating=payload.rating,
        teaching_attitude=payload.teaching_attitude,
        teaching_content=payload.teaching_content,
        teaching_method=payload.teaching_method,
        comment=payload.comment,
        status="SUBMITTED" if payload.submit else "DRAFT",
        submitted_at=datetime.now(timezone.utc) if payload.submit else None,
    )
    try:
        db.add(item)
        db.flush()
        record_event(
            db,
            request,
            action=SUBMIT_TEACHING_EVALUATION,
            actor_user_id=principal.user.id,
            actor_role=principal.role,
            target_type="teaching_evaluation",
            target_id=item.id,
            status_code=201,
        )
        db.commit()
        db.refresh(item)
        return item
    except IntegrityError as exc:
        db.rollback()
        raise AppError("EVALUATION_EXISTS", "本课程已提交评价", 409) from exc


def update_evaluation(
    db: Session, request: Request, item: TeachingEvaluation, payload: EvaluationUpdate, principal
):
    active_period(db, item.teaching_class_id)
    if item.status == "LOCKED":
        raise AppError("EVALUATION_LOCKED", "评价已锁定", 409)
    for field, value in payload.model_dump().items():
        setattr(item, field, value)
    record_event(
        db,
        request,
        action=UPDATE_TEACHING_EVALUATION,
        actor_user_id=principal.user.id,
        actor_role=principal.role,
        target_type="teaching_evaluation",
        target_id=item.id,
    )
    db.commit()
    db.refresh(item)
    return item
