from uuid import UUID

from pydantic import BaseModel, ConfigDict


class StudentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    student_no: str
    name: str
    major: str
    cohort_year: int
    class_name: str | None

