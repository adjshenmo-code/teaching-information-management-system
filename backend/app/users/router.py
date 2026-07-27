from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.auth.dependencies import Principal, require_roles
from app.core.errors import AppError
from app.core.responses import ok, page
from app.database.session import get_db
from app.users.models import User
from app.users.repository import list_users
from app.users.schemas import PasswordReset, StudentCreate, TeacherCreate, UserStatusUpdate
from app.users.service import change_status, create_account, reset_password

router = APIRouter(prefix="/admin/users", tags=["admin-users"])
admin_only = require_roles("SYSTEM_ADMIN")


@router.get("")
def get_users(
    request: Request,
    _principal: Annotated[Principal, Depends(admin_only)],
    db: Annotated[Session, Depends(get_db)],
    page_number: int = Query(1, alias="page", ge=1),
    page_size: int = Query(20, ge=1, le=100),
    role: str | None = Query(default=None, pattern=r"^(SYSTEM_ADMIN|TEACHER|STUDENT)$"),
    keyword: str | None = Query(default=None, max_length=64),
):
    rows, total = list_users(
        db, page=page_number, page_size=page_size, role=role, keyword=keyword
    )
    data = [
        {
            "id": str(user.id),
            "username": user.username,
            "status": user.status,
            "role": role_code,
            "is_system_account": user.is_system_account,
            "must_change_password": user.must_change_password,
            "display_name": student_name or teacher_name,
            "identifier": student_no or employee_no,
            "profile_id": str(student_id or teacher_id) if (student_id or teacher_id) else None,
            "last_login_at": user.last_login_at,
            "created_at": user.created_at,
        }
        for (
            user,
            role_code,
            student_id,
            student_name,
            student_no,
            teacher_id,
            teacher_name,
            employee_no,
        ) in rows
    ]
    return page(data, total, page_number, page_size, request.state.request_id)


@router.post("/teachers", status_code=status.HTTP_201_CREATED)
def create_teacher(
    payload: TeacherCreate,
    request: Request,
    principal: Annotated[Principal, Depends(admin_only)],
    db: Annotated[Session, Depends(get_db)],
):
    user = create_account(db, request, payload, principal.user)
    return ok({"id": str(user.id), "username": user.username}, request.state.request_id)


@router.post("/students", status_code=status.HTTP_201_CREATED)
def create_student(
    payload: StudentCreate,
    request: Request,
    principal: Annotated[Principal, Depends(admin_only)],
    db: Annotated[Session, Depends(get_db)],
):
    user = create_account(db, request, payload, principal.user)
    return ok({"id": str(user.id), "username": user.username}, request.state.request_id)


def target_user(db: Session, user_id: UUID) -> User:
    user = db.get(User, user_id)
    if not user:
        raise AppError("NOT_FOUND", "用户不存在", 404)
    return user


@router.put("/{user_id}/status")
def update_status(
    user_id: UUID,
    payload: UserStatusUpdate,
    request: Request,
    principal: Annotated[Principal, Depends(admin_only)],
    db: Annotated[Session, Depends(get_db)],
):
    change_status(db, request, target_user(db, user_id), payload.status, principal.user)
    return ok({"message": "账号状态已更新"}, request.state.request_id)


@router.post("/{user_id}/reset-password")
def admin_reset_password(
    user_id: UUID,
    payload: PasswordReset,
    request: Request,
    principal: Annotated[Principal, Depends(admin_only)],
    db: Annotated[Session, Depends(get_db)],
):
    reset_password(db, request, target_user(db, user_id), payload.new_password, principal.user)
    return ok({"message": "密码已重置"}, request.state.request_id)
