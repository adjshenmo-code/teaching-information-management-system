from sqlalchemy import select
from sqlalchemy.orm import Session

from app.courses.models import Course
from app.enrollments.models import Enrollment
from app.teaching_classes.models import TeachingClass
from app.timetables.models import TimetableEntry


def timetable_rows(db: Session, *, teacher_id=None, student_id=None):
    stmt = (
        select(TimetableEntry, TeachingClass, Course)
        .join(TeachingClass, TeachingClass.id == TimetableEntry.teaching_class_id)
        .join(Course, Course.id == TeachingClass.course_id)
    )
    if teacher_id is not None:
        stmt = stmt.where(TeachingClass.teacher_id == teacher_id)
    if student_id is not None:
        stmt = stmt.join(
            Enrollment, Enrollment.teaching_class_id == TeachingClass.id
        ).where(Enrollment.student_id == student_id, Enrollment.status == "ACTIVE")
    return db.execute(
        stmt.order_by(TimetableEntry.weekday, TimetableEntry.start_period)
    ).all()

