from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TeacherOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    employee_no: str
    name: str
    department: str
    title: str | None

