from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    request_id: str
    actor_user_id: UUID | None
    actor_role: str | None
    action: str
    target_type: str | None
    target_id: str | None
    result: str
    status_code: int
    occurred_at: datetime

