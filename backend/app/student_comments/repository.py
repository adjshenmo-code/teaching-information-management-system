from sqlalchemy import select
from sqlalchemy.orm import Session

from app.courses.models import Course
from app.student_comments.models import StudentComment
from app.teaching_classes.models import TeachingClass


def student_comments(db: Session, student_id):
    return db.execute(
        select(StudentComment, TeachingClass, Course)
        .join(TeachingClass, TeachingClass.id == StudentComment.teaching_class_id)
        .join(Course, Course.id == TeachingClass.course_id)
        .where(StudentComment.student_id == student_id)
        .order_by(StudentComment.updated_at.desc())
    ).all()

