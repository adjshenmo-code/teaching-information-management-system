from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    student_id: UUID
    learning_attitude: str | None = Field(default=None, max_length=500)
    class_performance: str | None = Field(default=None, max_length=500)
    homework_completion: str | None = Field(default=None, max_length=500)
    comment: str = Field(min_length=2, max_length=2000)


class CommentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    learning_attitude: str | None = Field(default=None, max_length=500)
    class_performance: str | None = Field(default=None, max_length=500)
    homework_completion: str | None = Field(default=None, max_length=500)
    comment: str = Field(min_length=2, max_length=2000)
    reason: str = Field(min_length=3, max_length=500)
    version: int = Field(ge=1)

