"""Case ownership enforcement helpers."""

import uuid

from fastapi import status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.middleware.error_handler import AppError
from app.models.case import Case
from app.models.user import User


async def verify_case_ownership(
    case_id: uuid.UUID,
    user: User,
    db: AsyncSession,
) -> Case:
    """Load an active (non-deleted) case owned by the given user.

    Raises 404 CASE_NOT_FOUND for missing, deleted, or foreign cases to avoid
    disclosing whether another user's case ID exists.
    """
    stmt = select(Case).where(
        Case.id == case_id,
        Case.owner_user_id == user.id,
        Case.deleted_at.is_(None),
    )
    result = await db.execute(stmt)
    case = result.scalar_one_or_none()
    if case is None:
        raise AppError(
            code="CASE_NOT_FOUND",
            message="The requested case could not be found.",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return case
