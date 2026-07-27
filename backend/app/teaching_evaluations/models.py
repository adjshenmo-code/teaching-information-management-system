from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, SmallInteger, String, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class EvaluationPeriod(Base):
    __tablename__ = "evaluation_periods"
    __table_args__ = (
        UniqueConstraint("academic_year", "semester", name="uq_evaluation_period_term"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    academic_year: Mapped[str] = mapped_column(String(9), nullable=False)
    semester: Mapped[str] = mapped_column(String(16), nullable=False)
    opens_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    closes_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="SCHEDULED", nullable=False)
    created_by: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class TeachingEvaluation(Base):
    __tablename__ = "teaching_evaluations"
    __table_args__ = (
        UniqueConstraint("student_id", "teaching_class_id", name="uq_evaluation_student_class"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    evaluation_period_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("evaluation_periods.id"), nullable=False
    )
    student_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("students.id"), nullable=False)
    teaching_class_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("teaching_classes.id"), nullable=False
    )
    rating: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    teaching_attitude: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    teaching_content: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    teaching_method: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    comment: Mapped[str | None] = mapped_column(String(2000))
    status: Mapped[str] = mapped_column(String(16), default="DRAFT", nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

