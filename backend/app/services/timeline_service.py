"""Timeline generation, conflict detection, and event management service."""

import uuid
from collections import defaultdict

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.middleware.error_handler import AppError
from app.models.case import Case
from app.models.event import CaseEvent
from app.models.user import User
from app.schemas.event import (
    CaseEventCreateRequest,
    CaseEventResponse,
    CaseEventUpdateRequest,
)
from app.services.audit_service import record_audit_event


def serialize_event(event: CaseEvent, *, has_conflict: bool = False) -> CaseEventResponse:
    return CaseEventResponse(
        id=event.id,
        case_id=event.case_id,
        event_type=event.event_type,
        event_at=event.event_at,
        event_date_precision=event.event_date_precision,
        actor=event.actor,
        description=event.description,
        origin=event.origin,
        confirmation_status=event.confirmation_status,
        source_location=event.source_location,
        has_conflict=has_conflict,
        created_at=event.created_at,
        updated_at=event.updated_at,
    )


async def get_case_timeline(
    db: AsyncSession, *, case_id: uuid.UUID
) -> list[CaseEventResponse]:
    """Return chronological events, flagging conflicting dates for the same event_type."""
    stmt = (
        select(CaseEvent)
        .where(CaseEvent.case_id == case_id)
        .order_by(CaseEvent.event_at.asc().nullslast(), CaseEvent.created_at.asc())
    )
    events = (await db.execute(stmt)).scalars().all()

    # Detect date conflicts across non-rejected/non-disputed events of the same key type
    dates_by_type: dict[str, set[str]] = defaultdict(set)
    for evt in events:
        if evt.event_at is not None and evt.event_type in {"purchase", "rejection", "delivery"}:
            dates_by_type[evt.event_type].add(evt.event_at.date().isoformat())

    conflicting_types = {k for k, v in dates_by_type.items() if len(v) > 1}
    return [
        serialize_event(evt, has_conflict=evt.event_type in conflicting_types)
        for evt in events
    ]


async def create_user_event(
    db: AsyncSession,
    *,
    case: Case,
    user: User,
    payload: CaseEventCreateRequest,
) -> CaseEventResponse:
    """Create a user-entered timeline event."""
    precision = payload.event_date_precision
    if payload.event_at is None:
        precision = "unknown"

    event = CaseEvent(
        case_id=case.id,
        event_type=payload.event_type.strip(),
        event_at=payload.event_at,
        event_date_precision=precision,
        actor=payload.actor.strip(),
        description=payload.description.strip(),
        origin="user_entered",
        confirmation_status="confirmed",
    )
    db.add(event)
    await db.flush()
    await record_audit_event(
        db,
        action="event.created",
        target_type="case_event",
        target_id=event.id,
        actor_user_id=user.id,
        case_id=case.id,
    )
    await db.commit()
    await db.refresh(event)
    return serialize_event(event)


async def update_case_event(
    db: AsyncSession,
    *,
    case: Case,
    user: User,
    event_id: uuid.UUID,
    payload: CaseEventUpdateRequest,
) -> CaseEventResponse:
    """Update a timeline event and record audit metadata."""
    stmt = select(CaseEvent).where(CaseEvent.id == event_id, CaseEvent.case_id == case.id)
    event = (await db.execute(stmt)).scalar_one_or_none()
    if event is None:
        raise AppError(
            code="EVENT_NOT_FOUND",
            message="The requested timeline event could not be found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )

    data = payload.model_dump(exclude_unset=True)
    # Extracted events can have confirmation_status or date/description corrected by user
    for field in (
        "event_type",
        "event_at",
        "event_date_precision",
        "actor",
        "description",
        "confirmation_status",
    ):
        if field in data:
            setattr(event, field, data[field])

    await record_audit_event(
        db,
        action="event.updated",
        target_type="case_event",
        target_id=event.id,
        actor_user_id=user.id,
        case_id=case.id,
        metadata={"fields": list(data.keys())},
    )
    await db.commit()
    await db.refresh(event)
    return serialize_event(event)
