from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TimetableEntryIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    teaching_class_id: UUID
    weekday: int = Field(ge=1, le=7)
    start_period: int = Field(ge=1, le=20)
    end_period: int = Field(ge=1, le=20)
    week_start: int = Field(ge=1, le=30)
    week_end: int = Field(ge=1, le=30)
    week_pattern: str = Field(default="ALL", pattern=r"^(ALL|ODD|EVEN)$")
    location: str = Field(min_length=1, max_length=128)

    @model_validator(mode="after")
    def validate_ranges(self):
        if self.end_period < self.start_period or self.week_end < self.week_start:
            raise ValueError("结束节次或周次不能小于开始值")
        return self

