from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TeachingClassIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    class_code: str = Field(min_length=2, max_length=32)
    course_id: UUID
    teacher_id: UUID
    academic_year: str = Field(pattern=r"^\d{4}-\d{4}$")
    semester: str = Field(pattern=r"^(SPRING|SUMMER|AUTUMN|WINTER)$")
    capacity: int = Field(default=50, ge=1, le=500)


class EnrollmentBatchIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    student_ids: list[UUID] = Field(min_length=1, max_length=200)

