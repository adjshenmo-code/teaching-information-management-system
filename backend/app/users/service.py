from datetime import datetime, timezone

from fastapi import Request
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.actions import CREATE_USER, DISABLE_USER, ENABLE_USER, RESET_PASSWORD
from app.audit.service import record_event
from app.auth.password import hash_password
from app.core.errors import AppError
from app.students.models import Student
from app.teachers.models import Teacher
from app.users.models import AuthSession, User, UserRole
from app.users.repository import role_id
from app.users.schemas import StudentCreate, TeacherCreate


def create_account(db: Session, request: Request, payload: TeacherCreate | StudentCreate, actor: User):
    role_code = "TEACHER" if isinstance(payload, TeacherCreate) else "STUDENT"
    user = User(
        username=payload.username.strip().lower(),
        password_hash=hash_password(payload.initial_password),
        must_change_password=True,
        role_editable=False,
    )
    try:
        db.add(user)
        db.flush()
        db.add(UserRole(user_id=user.id, role_id=role_id(db, role_code), granted_by=actor.id))
        if isinstance(payload, TeacherCreate):
            db.add(
                Teacher(
                    user_id=user.id,
                    employee_no=payload.employee_no.strip(),
                    name=payload.name.strip(),
                    department=payload.department.strip(),
                    title=payload.title.strip() if payload.title else None,
                )
            )
        else:
            db.add(
                Student(
                    user_id=user.id,
                    student_no=payload.student_no.strip(),
                    name=payload.name.strip(),
                    major=payload.major.strip(),
                    cohort_year=payload.cohort_year,
                    class_name=payload.class_name.strip() if payload.class_name else None,
                )
            )
        record_event(
            db,
            request,
            action=CREATE_USER,
            actor_user_id=actor.id,
            actor_role="SYSTEM_ADMIN",
            target_type="user",
            target_id=user.id,
            new_data={"username": user.username, "role": role_code},
            status_code=201,
        )
        db.commit()
        db.refresh(user)
        return user
    except IntegrityError as exc:
        db.rollback()
        raise AppError("DUPLICATE_ACCOUNT", "用户名、工号或学号已存在", 409) from exc


def change_status(db: Session, request: Request, target: User, status: str, actor: User):
    if target.is_system_account:
        record_event(
            db,
            request,
            action="ACCESS_DENIED",
            actor_user_id=actor.id,
            actor_role="SYSTEM_ADMIN",
            target_type="user",
            target_id=target.id,
            result="DENIED",
            status_code=403,
        )
        db.commit()
        raise AppError("SYSTEM_ACCOUNT_PROTECTED", "系统管理员账号受保护", 403)
    old = target.status
    target.status = status
    if status == "DISABLED":
        target.session_version += 1
        db.execute(
            update(AuthSession)
            .where(AuthSession.user_id == target.id, AuthSession.revoked_at.is_(None))
            .values(revoked_at=datetime.now(timezone.utc), revoked_reason="ACCOUNT_DISABLED")
        )
    record_event(
        db,
        request,
        action=ENABLE_USER if status == "ACTIVE" else DISABLE_USER,
        actor_user_id=actor.id,
        actor_role="SYSTEM_ADMIN",
        target_type="user",
        target_id=target.id,
        old_data={"status": old},
        new_data={"status": status},
    )
    db.commit()


def reset_password(db: Session, request: Request, target: User, new_password: str, actor: User):
    if target.is_system_account:
        raise AppError("SYSTEM_ACCOUNT_PROTECTED", "系统管理员只能由本人修改密码", 403)
    target.password_hash = hash_password(new_password)
    target.must_change_password = True
    target.session_version += 1
    db.execute(
        update(AuthSession)
        .where(AuthSession.user_id == target.id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now(timezone.utc), revoked_reason="PASSWORD_RESET")
    )
    record_event(
        db,
        request,
        action=RESET_PASSWORD,
        actor_user_id=actor.id,
        actor_role="SYSTEM_ADMIN",
        target_type="user",
        target_id=target.id,
    )
    db.commit()

