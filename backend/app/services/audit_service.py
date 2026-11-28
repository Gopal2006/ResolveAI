"""Audit logging service for security-relevant and case actions."""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.middleware.request_id import get_request_id
from app.models.job import AuditEvent


async def record_audit_event(
    db: AsyncSession,
    *,
    action: str,
    target_type: str,
    target_id: str | uuid.UUID,
    outcome: str = "success",
    actor_user_id: uuid.UUID | None = None,
    case_id: uuid.UUID | None = None,
    metadata: dict[str, Any] | None = None,
) -> AuditEvent:
    """Persist an audit event without sensitive document payloads or secrets."""
    event = AuditEvent(
        actor_user_id=actor_user_id,
        case_id=case_id,
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        outcome=outcome,
        request_id=get_request_id(),
        metadata_json=metadata,
    )
    db.add(event)
    return event
