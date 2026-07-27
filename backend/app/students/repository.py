from sqlalchemy import select
from sqlalchemy.orm import Session

from app.students.models import Student


def by_user_id(db: Session, user_id) -> Student | None:
    return db.scalar(select(Student).where(Student.user_id == user_id))

