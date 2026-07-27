from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.auth.dependencies import Principal, require_roles
from app.core.responses import ok
from app.database.session import get_db
from app.teachers.schemas import TeacherOut
from app.teachers.service import current_teacher

router = APIRouter(prefix="/teacher/me", tags=["teacher"])


@router.get("/profile")
def my_profile(
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("TEACHER"))],
    db: Annotated[Session, Depends(get_db)],
):
    teacher = current_teacher(db, principal.user.id)
    return ok(TeacherOut.model_validate(teacher).model_dump(mode="json"), request.state.request_id)

