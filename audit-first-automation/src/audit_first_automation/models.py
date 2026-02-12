from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


class AuditEvent(BaseModel):
    """
    Canonical representation of an audit event.
    """
    id: str = Field(default_factory=lambda: str(uuid4()), description="Unique identifier for the event")
    occurred_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp when the event occurred in UTC"
    )
    actor: str = Field(..., description="The entity performing the action (user, service, bot)")
    action: str = Field(..., description="The action performed (verb)")
    subject: str = Field(..., description="The entity being acted upon")
    outcome: str = Field(..., description="The result of the action (success, failure, denied)")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional context")
    signature: Optional[str] = Field(None, description="Cryptographic signature of the event for non-repudiation")

    @field_validator("occurred_at")
    @classmethod
    def ensure_timezone(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v

    def serialize(self) -> str:
        """Returns a JSON string representation of the event."""
        return self.model_dump_json()

    def to_record(self) -> Dict[str, Any]:
        """Returns a dictionary representation of the event, with ISO formatted dates."""
        return self.model_dump(mode='json')
