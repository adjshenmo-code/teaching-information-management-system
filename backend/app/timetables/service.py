from fastapi import Request
from sqlalchemy.orm import Session

from app.audit.actions import VIEW_TIMETABLE
from app.audit.service import record_event
from app.timetables.repository import timetable_rows


def serialize_rows(rows):
    return [
        {
            "id": str(entry.id),
            "teaching_class_id": str(teaching_class.id),
            "class_code": teaching_class.class_code,
            "course_code": course.course_code,
            "course_name": course.name,
            "weekday": entry.weekday,
            "start_period": entry.start_period,
            "end_period": entry.end_period,
            "week_start": entry.week_start,
            "week_end": entry.week_end,
            "week_pattern": entry.week_pattern,
            "location": entry.location,
        }
        for entry, teaching_class, course in rows
    ]


def get_timetable(db: Session, request: Request, principal, *, teacher_id=None, student_id=None):
    rows = timetable_rows(db, teacher_id=teacher_id, student_id=student_id)
    record_event(
        db,
        request,
        action=VIEW_TIMETABLE,
        actor_user_id=principal.user.id,
        actor_role=principal.role,
        target_type="timetable",
        new_data={"result_count": len(rows)},
    )
    db.commit()
    return serialize_rows(rows)

