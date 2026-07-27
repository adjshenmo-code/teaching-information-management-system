from pydantic import BaseModel, ConfigDict, Field


class ImportConfirm(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1)

