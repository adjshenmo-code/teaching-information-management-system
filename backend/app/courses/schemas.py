from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CourseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    course_code: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=1, max_length=128)
    credit: Decimal = Field(gt=0, le=20, decimal_places=1)
    total_hours: int = Field(ge=1, le=500)
    department: str | None = Field(default=None, max_length=128)


class CourseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    course_code: str
    name: str
    credit: Decimal
    total_hours: int
    department: str | None
    status: str

