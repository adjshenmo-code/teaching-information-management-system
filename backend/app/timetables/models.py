from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, SmallInteger, String, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class TimetableEntry(Base):
    __tablename__ = "timetable_entries"
    __table_args__ = (
        UniqueConstraint(
            "teaching_class_id",
            "weekday",
            "start_period",
            "end_period",
            "week_start",
            "week_end",
            "week_pattern",
            "location",
            name="uq_timetable_exact",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    teaching_class_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("teaching_classes.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    weekday: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    start_period: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    end_period: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    week_start: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    week_end: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    week_pattern: Mapped[str] = mapped_column(String(8), default="ALL", nullable=False)
    location: Mapped[str] = mapped_column(String(128), nullable=False)
    source_import_job_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("import_jobs.id", ondelete="SET NULL")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

