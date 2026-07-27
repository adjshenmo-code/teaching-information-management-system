from fastapi import Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.actions import CREATE_STUDENT_COMMENT, UPDATE_STUDENT_COMMENT
from app.audit.service import record_access_denied, record_event
from app.core.errors import AppError
from app.enrollments.models import Enrollment
from app.student_comments.models import StudentComment, StudentCommentHistory
from app.student_comments.schemas import CommentCreate, CommentUpdate
from app.teaching_classes.models import TeachingClass


def owned_class(db: Session, class_id, teacher_id, request=None, principal=None):
    item = db.scalar(
        select(TeachingClass).where(
            TeachingClass.id == class_id, TeachingClass.teacher_id == teacher_id
        )
    )
    if not item:
        if request is not None and principal is not None:
            record_access_denied(
                db,
                request,
                principal,
                target_type="teaching_class",
                target_id=class_id,
            )
        raise AppError("FORBIDDEN", "无权执行此操作", 403)
    return item


def create_comment(db: Session, request: Request, class_id, payload: CommentCreate, principal, teacher_id):
    owned_class(db, class_id, teacher_id, request, principal)
    enrollment = db.scalar(
        select(Enrollment).where(
            Enrollment.student_id == payload.student_id,
            Enrollment.teaching_class_id == class_id,
            Enrollment.status == "ACTIVE",
        )
    )
    if not enrollment:
        raise AppError("FORBIDDEN", "无权执行此操作", 403)
    item = StudentComment(
        **payload.model_dump(),
        teaching_class_id=class_id,
        created_by=principal.user.id,
        updated_by=principal.user.id,
    )
    try:
        db.add(item)
        db.flush()
        record_event(
            db,
            request,
            action=CREATE_STUDENT_COMMENT,
            actor_user_id=principal.user.id,
            actor_role=principal.role,
            target_type="student_comment",
            target_id=item.id,
            status_code=201,
        )
        db.commit()
        db.refresh(item)
        return item
    except IntegrityError as exc:
        db.rollback()
        raise AppError("COMMENT_EXISTS", "该学生已有本课程评语", 409) from exc


def update_comment(
    db: Session, request: Request, class_id, comment_id, payload: CommentUpdate, principal, teacher_id
):
    owned_class(db, class_id, teacher_id, request, principal)
    item = db.scalar(
        select(StudentComment)
        .where(
            StudentComment.id == comment_id,
            StudentComment.teaching_class_id == class_id,
            StudentComment.created_by == principal.user.id,
        )
        .with_for_update()
    )
    if not item:
        raise AppError("FORBIDDEN", "无权执行此操作", 403)
    if item.version != payload.version:
        raise AppError("VERSION_CONFLICT", "数据已更新，请刷新后重试", 409)
    fields = ("learning_attitude", "class_performance", "homework_completion", "comment")
    old = {field: getattr(item, field) for field in fields}
    new = {field: getattr(payload, field) for field in fields}
    db.add(
        StudentCommentHistory(
            student_comment_id=item.id,
            old_content=old,
            new_content=new,
            reason=payload.reason.strip(),
            operator_id=principal.user.id,
            request_id=request.state.request_id,
        )
    )
    for field, value in new.items():
        setattr(item, field, value)
    item.version += 1
    item.updated_by = principal.user.id
    record_event(
        db,
        request,
        action=UPDATE_STUDENT_COMMENT,
        actor_user_id=principal.user.id,
        actor_role=principal.role,
        target_type="student_comment",
        target_id=item.id,
        old_data=old,
        new_data={**new, "reason": payload.reason},
    )
    db.commit()
    db.refresh(item)
    return item
