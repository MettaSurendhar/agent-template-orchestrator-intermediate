from fastapi import APIRouter, Request

from api.schemas.audit import AuditLogResponse
from api.utils import sqlite_util

router = APIRouter(prefix="/audit", tags=["Audit"])


@router.get("", response_model=AuditLogResponse)
async def get_audit_log(request: Request, limit: int = 100):
    """Fetch the current user's recent audit events (registrations, logins, run lifecycle events)."""
    user_id = request.state.user_id
    return AuditLogResponse(events=sqlite_util.get_audit_log(user_id=user_id, limit=limit))
