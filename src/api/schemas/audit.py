from pydantic import BaseModel


class AuditEvent(BaseModel):
    """A single audit log entry."""

    id: str
    user_id: str | None
    run_id: str | None
    event_type: str
    description: str
    timestamp: str


class AuditLogResponse(BaseModel):
    """Recent audit events."""

    events: list[AuditEvent]
