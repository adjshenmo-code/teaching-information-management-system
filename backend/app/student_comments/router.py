from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.dependencies import Principal, require_roles
from app.core.responses import ok
from app.database.session import get_db
from app.student_comments.models import StudentComment
from app.student_comments.repository import student_comments
from app.student_comments.schemas import CommentCreate, CommentUpdate
from app.student_comments.service import create_comment, update_comment
from app.students.models import Student
from app.students.service import current_student
from app.teachers.service import current_teacher
from app.teaching_classes.models import TeachingClass

router = APIRouter(tags=["student-comments"])


def comment_json(item, student=None, teaching_class=None, course=None):
    result = {
        "id": str(item.id),
        "student_id": str(item.student_id),
        "teaching_class_id": str(item.teaching_class_id),
        "learning_attitude": item.learning_attitude,
        "class_performance": item.class_performance,
        "homework_completion": item.homework_completion,
        "comment": item.comment,
        "version": item.version,
        "updated_at": item.updated_at,
    }
    if student:
        result.update({"student_name": student.name, "student_no": student.student_no})
    if course:
        result["course_name"] = course.name
    if teaching_class:
        result["class_code"] = teaching_class.class_code
    return result


@router.get("/teacher/me/student-comments")
def teacher_comments(
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("TEACHER"))],
    db: Annotated[Session, Depends(get_db)],
):
    teacher = current_teacher(db, principal.user.id)
    rows = db.execute(
        select(StudentComment, Student)
        .join(Student, Student.id == StudentComment.student_id)
        .join(TeachingClass, TeachingClass.id == StudentComment.teaching_class_id)
        .where(
            StudentComment.created_by == principal.user.id,
            TeachingClass.teacher_id == teacher.id,
        )
        .order_by(StudentComment.updated_at.desc())
    ).all()
    return ok([comment_json(item, student) for item, student in rows], request.state.request_id)


@router.post("/teacher/me/classes/{class_id}/student-comments", status_code=status.HTTP_201_CREATED)
def add_comment(
    class_id: UUID,
    payload: CommentCreate,
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("TEACHER"))],
    db: Annotated[Session, Depends(get_db)],
):
    teacher = current_teacher(db, principal.user.id)
    item = create_comment(db, request, class_id, payload, principal, teacher.id)
    return ok(comment_json(item), request.state.request_id)


@router.patch("/teacher/me/classes/{class_id}/student-comments/{comment_id}")
def edit_comment(
    class_id: UUID,
    comment_id: UUID,
    payload: CommentUpdate,
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("TEACHER"))],
    db: Annotated[Session, Depends(get_db)],
):
    teacher = current_teacher(db, principal.user.id)
    item = update_comment(
        db, request, class_id, comment_id, payload, principal, teacher.id
    )
    return ok(comment_json(item), request.state.request_id)


@router.get("/student/me/comments")
def my_comments(
    request: Request,
    principal: Annotated[Principal, Depends(require_roles("STUDENT"))],
    db: Annotated[Session, Depends(get_db)],
):
    student = current_student(db, principal.user.id)
    rows = student_comments(db, student.id)
    return ok(
        [comment_json(item, teaching_class=tc, course=course) for item, tc, course in rows],
        request.state.request_id,
    )
