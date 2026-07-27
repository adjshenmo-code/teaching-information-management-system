from sqlalchemy import select
from sqlalchemy.orm import Session

from app.teachers.models import Teacher


def by_user_id(db: Session, user_id) -> Teacher | None:
    return db.scalar(select(Teacher).where(Teacher.user_id == user_id))

