from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.auth.dependencies import Principal, require_roles
from app.core.responses import ok
from app.database.session import get_db
from app.students.schemas import StudentOut
from app.students.service import current_student

router = APIRouter(prefix="/student/me", tags=["student"])


@router.get("/profile")
def my_profile(
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("STUDENT"))],
    db: Annotated[Session, Depends(get_db)],
):
    student = current_student(db, principal.user.id)
    return ok(StudentOut.model_validate(student).model_dump(mode="json"), request.state.request_id)

