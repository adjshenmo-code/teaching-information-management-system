from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EvaluationIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    teaching_class_id: UUID
    rating: int = Field(ge=1, le=5)
    teaching_attitude: int = Field(ge=1, le=5)
    teaching_content: int = Field(ge=1, le=5)
    teaching_method: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)
    submit: bool = True


class EvaluationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rating: int = Field(ge=1, le=5)
    teaching_attitude: int = Field(ge=1, le=5)
    teaching_content: int = Field(ge=1, le=5)
    teaching_method: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)

