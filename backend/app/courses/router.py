from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.auth.dependencies import Principal, require_roles
from app.core.responses import ok, page
from app.courses.repository import list_courses
from app.courses.schemas import CourseIn, CourseOut
from app.courses.service import create_course
from app.database.session import get_db

router = APIRouter(prefix="/admin/courses", tags=["courses"])


@router.get("")
def get_courses(
    request: Request,
    _principal: Annotated[Principal, Depends(require_roles("SYSTEM_ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
    page_number: int = Query(1, alias="page", ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: str | None = Query(default=None, max_length=64),
):
    rows, total = list_courses(db, page_number, page_size, keyword)
    return page(
        [CourseOut.model_validate(row).model_dump(mode="json") for row in rows],
        total,
        page_number,
        page_size,
        request.state.request_id,
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def add_course(
    payload: CourseIn,
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("SYSTEM_ADMIN"))],
    db: Annotated[Session, Depends(get_db)],
):
    course = create_course(db, request, payload, principal.user.id)
    return ok(CourseOut.model_validate(course).model_dump(mode="json"), request.state.request_id)

