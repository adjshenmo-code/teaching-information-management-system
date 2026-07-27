from sqlalchemy import select
from sqlalchemy.orm import Session

from app.teaching_evaluations.models import TeachingEvaluation


def student_evaluations(db: Session, student_id):
    return db.scalars(
        select(TeachingEvaluation)
        .where(TeachingEvaluation.student_id == student_id)
        .order_by(TeachingEvaluation.updated_at.desc())
    ).all()

