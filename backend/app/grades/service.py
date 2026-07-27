from decimal import Decimal, ROUND_HALF_UP

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.actions import CREATE_GRADE, UPDATE_GRADE
from app.audit.service import record_access_denied, record_event
from app.core.errors import AppError
from app.enrollments.models import Enrollment
from app.grades.models import Grade, GradeHistory
from app.grades.schemas import GradeCreate, GradeUpdate
from app.teaching_classes.models import TeachingClass

TWOPLACES = Decimal("0.01")


def calculate_final(usual: Decimal, exam: Decimal) -> Decimal:
    return (usual * Decimal("0.40") + exam * Decimal("0.60")).quantize(
        TWOPLACES, rounding=ROUND_HALF_UP
    )


def teacher_owned_class(
    db: Session,
    class_id,
    teacher_id,
    request: Request | None = None,
    principal=None,
) -> TeachingClass:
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


def create_grade(
    db: Session, request: Request, class_id, payload: GradeCreate, principal, teacher_id
) -> Grade:
    teacher_owned_class(db, class_id, teacher_id, request, principal)
    enrollment = db.scalar(
        select(Enrollment).where(
            Enrollment.student_id == payload.student_id,
            Enrollment.teaching_class_id == class_id,
            Enrollment.status == "ACTIVE",
        )
    )
    if not enrollment:
        raise AppError("FORBIDDEN", "无权执行此操作", 403)
    grade = Grade(
        student_id=payload.student_id,
        teaching_class_id=class_id,
        usual_score=payload.usual_score,
        exam_score=payload.exam_score,
        final_score=calculate_final(payload.usual_score, payload.exam_score),
        created_by=principal.user.id,
        updated_by=principal.user.id,
    )
    try:
        db.add(grade)
        db.flush()
        record_event(
            db,
            request,
            action=CREATE_GRADE,
            actor_user_id=principal.user.id,
            actor_role=principal.role,
            target_type="grade",
            target_id=grade.id,
            new_data={
                "usual_score": str(grade.usual_score),
                "exam_score": str(grade.exam_score),
                "final_score": str(grade.final_score),
            },
            status_code=201,
        )
        db.commit()
        db.refresh(grade)
        return grade
    except IntegrityError as exc:
        db.rollback()
        raise AppError("GRADE_EXISTS", "该学生已有当前成绩", 409) from exc


def update_grade(
    db: Session,
    request: Request,
    class_id,
    grade_id,
    payload: GradeUpdate,
    principal,
    teacher_id,
) -> Grade:
    teacher_owned_class(db, class_id, teacher_id, request, principal)
    grade = db.scalar(
        select(Grade)
        .where(Grade.id == grade_id, Grade.teaching_class_id == class_id)
        .with_for_update()
    )
    if not grade:
        raise AppError("FORBIDDEN", "无权执行此操作", 403)
    if grade.status == "LOCKED":
        raise AppError("GRADE_LOCKED", "成绩已锁定，不能直接修改", 409)
    if grade.version != payload.version:
        raise AppError("VERSION_CONFLICT", "数据已被其他操作更新，请刷新后重试", 409)
    reason = payload.reason.strip()
    if len(reason) < 3:
        raise AppError("REASON_REQUIRED", "修改原因不能为空", 422)
    new_final = calculate_final(payload.usual_score, payload.exam_score)
    history = GradeHistory(
        grade_id=grade.id,
        from_version=grade.version,
        to_version=grade.version + 1,
        old_usual_score=grade.usual_score,
        new_usual_score=payload.usual_score,
        old_exam_score=grade.exam_score,
        new_exam_score=payload.exam_score,
        old_final_score=grade.final_score,
        new_final_score=new_final,
        old_status=grade.status,
        new_status=grade.status,
        reason=reason,
        operator_id=principal.user.id,
        request_id=request.state.request_id,
        client_ip=request.client.host if request.client else None,
    )
    old_data = {
        "usual_score": str(grade.usual_score),
        "exam_score": str(grade.exam_score),
        "final_score": str(grade.final_score),
        "version": grade.version,
    }
    grade.usual_score = payload.usual_score
    grade.exam_score = payload.exam_score
    grade.final_score = new_final
    grade.version += 1
    grade.updated_by = principal.user.id
    db.add(history)
    record_event(
        db,
        request,
        action=UPDATE_GRADE,
        actor_user_id=principal.user.id,
        actor_role=principal.role,
        target_type="grade",
        target_id=grade.id,
        old_data=old_data,
        new_data={
            "usual_score": str(grade.usual_score),
            "exam_score": str(grade.exam_score),
            "final_score": str(grade.final_score),
            "version": grade.version,
            "reason": reason,
        },
    )
    db.commit()
    db.refresh(grade)
    return grade


def change_grade_status(db: Session, request: Request, grade: Grade, status: str, principal, reason: str):
    allowed = {("DRAFT", "PUBLISHED"), ("PUBLISHED", "LOCKED")}
    if (grade.status, status) not in allowed:
        raise AppError("INVALID_GRADE_STATUS", "当前成绩状态不允许该操作", 409)
    history = GradeHistory(
        grade_id=grade.id,
        from_version=grade.version,
        to_version=grade.version + 1,
        old_usual_score=grade.usual_score,
        new_usual_score=grade.usual_score,
        old_exam_score=grade.exam_score,
        new_exam_score=grade.exam_score,
        old_final_score=grade.final_score,
        new_final_score=grade.final_score,
        old_status=grade.status,
        new_status=status,
        reason=reason,
        operator_id=principal.user.id,
        request_id=request.state.request_id,
        client_ip=request.client.host if request.client else None,
    )
    grade.status = status
    grade.version += 1
    grade.updated_by = principal.user.id
    db.add(history)
    record_event(
        db,
        request,
        action="CHANGE_GRADE_STATUS",
        actor_user_id=principal.user.id,
        actor_role=principal.role,
        target_type="grade",
        target_id=grade.id,
        new_data={"status": status, "reason": reason},
    )
    db.commit()
