from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TeacherCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=3, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    initial_password: str = Field(min_length=10, max_length=128)
    employee_no: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=1, max_length=64)
    department: str = Field(min_length=1, max_length=128)
    title: str | None = Field(default=None, max_length=64)


class StudentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=3, max_length=64, pattern=r"^[A-Za-z0-9._-]+$")
    initial_password: str = Field(min_length=10, max_length=128)
    student_no: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=1, max_length=64)
    major: str = Field(min_length=1, max_length=128)
    cohort_year: int = Field(ge=2000, le=2100)
    class_name: str | None = Field(default=None, max_length=64)


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str | None = Field(
        default=None, min_length=3, max_length=64, pattern=r"^[A-Za-z0-9._-]+$"
    )


class UserStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: str = Field(pattern=r"^(ACTIVE|DISABLED)$")


class PasswordReset(BaseModel):
    model_config = ConfigDict(extra="forbid")
    new_password: str = Field(min_length=10, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    username: str
    status: str
    is_system_account: bool
    must_change_password: bool
    last_login_at: datetime | None
    created_at: datetime
    role: str
    display_name: str | None = None
    identifier: str | None = None

