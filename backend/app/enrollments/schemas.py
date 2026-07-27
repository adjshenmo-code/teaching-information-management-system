from uuid import UUID

from pydantic import BaseModel, ConfigDict


class EnrollmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    student_id: UUID
    teaching_class_id: UUID
    status: str

