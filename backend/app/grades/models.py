from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class Grade(Base):
    __tablename__ = "grades"
    __table_args__ = (
        UniqueConstraint("student_id", "teaching_class_id", name="uq_grade_student_class"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    student_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("students.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    teaching_class_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("teaching_classes.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    usual_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    exam_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    final_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="DRAFT", nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_by: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False)
    updated_by: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class GradeHistory(Base):
    __tablename__ = "grade_histories"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    grade_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("grades.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    from_version: Mapped[int] = mapped_column(Integer, nullable=False)
    to_version: Mapped[int] = mapped_column(Integer, nullable=False)
    old_usual_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    new_usual_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    old_exam_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    new_exam_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    old_final_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    new_final_score: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    old_status: Mapped[str] = mapped_column(String(16), nullable=False)
    new_status: Mapped[str] = mapped_column(String(16), nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    operator_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False)
    request_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    client_ip: Mapped[str | None] = mapped_column(String(64))
    succeeded: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

