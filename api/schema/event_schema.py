from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, field_validator


class EventInput(BaseModel):
    event_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    ts: datetime
    host_id: UUID
    source: str = Field(min_length=1, max_length=128)
    event_category: str = Field(min_length=1, max_length=64)
    event_action: str = Field(min_length=1, max_length=128)
    outcome: Literal["success", "failure", "unknown"] = "unknown"
    user_name: str = Field(default="", max_length=256)
    retention_days: int = Field(default=30, ge=1, le=3650)

    @field_validator("ts")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("ts must include a timezone")
        return value.astimezone(UTC)
