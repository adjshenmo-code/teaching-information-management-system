from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class StudentComment(Base):
    __tablename__ = "student_comments"
    __table_args__ = (
        UniqueConstraint("student_id", "teaching_class_id", name="uq_comment_student_class"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    student_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("students.id"), nullable=False)
    teaching_class_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("teaching_classes.id"), nullable=False
    )
    learning_attitude: Mapped[str | None] = mapped_column(String(500))
    class_performance: Mapped[str | None] = mapped_column(String(500))
    homework_completion: Mapped[str | None] = mapped_column(String(500))
    comment: Mapped[str] = mapped_column(String(2000), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_by: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False)
    updated_by: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class StudentCommentHistory(Base):
    __tablename__ = "student_comment_histories"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    student_comment_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("student_comments.id", ondelete="RESTRICT"), nullable=False
    )
    old_content: Mapped[dict] = mapped_column(JSON, nullable=False)
    new_content: Mapped[dict] = mapped_column(JSON, nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    operator_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.id"), nullable=False)
    request_id: Mapped[str] = mapped_column(String(36), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

