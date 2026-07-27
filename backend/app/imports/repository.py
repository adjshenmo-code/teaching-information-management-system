from sqlalchemy import select
from sqlalchemy.orm import Session

from app.imports.models import ImportError, ImportJob, ImportStagingRow


def get_job(db: Session, job_id) -> ImportJob | None:
    return db.get(ImportJob, job_id)


def job_errors(db: Session, job_id):
    return db.scalars(
        select(ImportError)
        .where(ImportError.job_id == job_id)
        .order_by(ImportError.row_number, ImportError.field_name)
    ).all()


def job_rows(db: Session, job_id):
    return db.scalars(
        select(ImportStagingRow)
        .where(ImportStagingRow.job_id == job_id)
        .order_by(ImportStagingRow.row_number)
    ).all()

