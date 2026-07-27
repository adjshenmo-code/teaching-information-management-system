from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enrollments.models import Enrollment


def active_enrollment(db: Session, student_id, class_id) -> Enrollment | None:
    return db.scalar(
        select(Enrollment).where(
            Enrollment.student_id == student_id,
            Enrollment.teaching_class_id == class_id,
            Enrollment.status == "ACTIVE",
        )
    )

