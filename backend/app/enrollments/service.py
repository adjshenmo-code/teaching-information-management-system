from sqlalchemy.orm import Session

from app.enrollments.repository import active_enrollment


def is_enrolled(db: Session, student_id, class_id) -> bool:
    return active_enrollment(db, student_id, class_id) is not None

