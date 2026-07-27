from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


Score = Decimal


class GradeCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    student_id: UUID
    usual_score: Score = Field(ge=0, le=100, decimal_places=2)
    exam_score: Score = Field(ge=0, le=100, decimal_places=2)


class GradeUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    usual_score: Score = Field(ge=0, le=100, decimal_places=2)
    exam_score: Score = Field(ge=0, le=100, decimal_places=2)
    reason: str = Field(min_length=3, max_length=500)
    version: int = Field(ge=1)


class GradeStatusChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1)
    reason: str = Field(default="成绩状态更新", min_length=3, max_length=500)

