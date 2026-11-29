"""Case management service."""

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.jobs.dispatcher import enqueue_job
from app.models.base import utc_now
from app.models.case import Case
from app.models.user import User
from app.schemas.case import CaseCreateRequest, CaseLocation, CaseResponse, CaseUpdateRequest
from app.services.audit_service import record_audit_event


def serialize_case(case: Case) -> CaseResponse:
    """Serialize Case ORM model to API CaseResponse shape."""
    location: CaseLocation | None = None
    if case.location_state or case.location_city:
        location = CaseLocation(
            state=case.location_state or "",
            city=case.location_city or "",
        )
    return CaseResponse(
        id=case.id,
        title=case.title,
        category=case.category,
        product_or_service=case.product_or_service,
        model_or_identifier=case.model_or_identifier,
        seller_name=case.seller_name,
        manufacturer_name=case.manufacturer_name,
        purchase_date=case.purchase_date,
        location=location,
        issue_summary=case.issue_summary,
        requested_outcome=case.requested_outcome,
        status=case.status,
        created_at=case.created_at,
        updated_at=case.updated_at,
    )


async def list_cases(
    db: AsyncSession,
    *,
    user: User,
    page: int = 1,
    per_page: int = 20,
    status_filter: str | None = None,
    updated_after: datetime | None = None,
) -> tuple[list[CaseResponse], int]:
    """List paginated active cases owned by the user."""
    conditions = [Case.owner_user_id == user.id, Case.deleted_at.is_(None)]
    if status_filter:
        conditions.append(Case.status == status_filter)
    if updated_after:
        conditions.append(Case.updated_at >= updated_after)

    count_stmt = select(func.count()).select_from(Case).where(*conditions)
    total = int((await db.execute(count_stmt)).scalar_one())

    offset = (page - 1) * per_page
    stmt = (
        select(Case)
        .where(*conditions)
        .order_by(Case.updated_at.desc())
        .offset(offset)
        .limit(per_page)
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [serialize_case(c) for c in rows], total


async def create_case(
    db: AsyncSession, *, user: User, payload: CaseCreateRequest
) -> CaseResponse:
    """Create a new consumer-dispute case."""
    case = Case(
        owner_user_id=user.id,
        title=payload.title.strip(),
        category=payload.category.strip(),
        product_or_service=payload.product_or_service.strip(),
        model_or_identifier=payload.model_or_identifier,
        seller_name=payload.seller_name,
        manufacturer_name=payload.manufacturer_name,
        purchase_date=payload.purchase_date,
        location_state=payload.location_state,
        location_city=payload.location_city,
        issue_summary=payload.issue_summary.strip(),
        requested_outcome=payload.requested_outcome,
        status="draft",
    )
    db.add(case)
    await db.flush()
    await record_audit_event(
        db,
        action="case.created",
        target_type="case",
        target_id=case.id,
        actor_user_id=user.id,
        case_id=case.id,
    )
    await db.commit()
    await db.refresh(case)
    return serialize_case(case)


async def update_case(
    db: AsyncSession, *, user: User, case: Case, payload: CaseUpdateRequest
) -> CaseResponse:
    """Partially update user-editable case fields."""
    editable_fields = (
        "title",
        "category",
        "product_or_service",
        "model_or_identifier",
        "seller_name",
        "manufacturer_name",
        "purchase_date",
        "location_state",
        "location_city",
        "issue_summary",
        "requested_outcome",
        "status",
    )
    changed_fields: list[str] = []
    data = payload.model_dump(exclude_unset=True)
    if "location" in data:
        if data["location"] is not None:
            data["location_state"] = payload.location_state
            data["location_city"] = payload.location_city
        else:
            data["location_state"] = None
            data["location_city"] = None

    for field in editable_fields:
        if field in data:
            setattr(case, field, data[field])
            changed_fields.append(field)

    await record_audit_event(
        db,
        action="case.updated",
        target_type="case",
        target_id=case.id,
        actor_user_id=user.id,
        case_id=case.id,
        metadata={"fields": changed_fields},
    )
    await db.commit()
    await db.refresh(case)
    return serialize_case(case)


async def initiate_case_deletion(
    db: AsyncSession, *, user: User, case: Case
) -> uuid.UUID:
    """Immediately revoke case access and enqueue cascading deletion job."""
    case.deleted_at = utc_now()
    job = await enqueue_job(
        db,
        job_type="case_deletion",
        task_name="run_case_deletion",
        target_id=case.id,
        case_id=case.id,
        idempotency_key=f"case_delete:{case.id}",
        task_args=(str(case.id),),
    )
    await record_audit_event(
        db,
        action="case.deletion_requested",
        target_type="case",
        target_id=case.id,
        actor_user_id=user.id,
        case_id=case.id,
        metadata={"job_id": str(job.id)},
    )
    await db.commit()
    return job.id
