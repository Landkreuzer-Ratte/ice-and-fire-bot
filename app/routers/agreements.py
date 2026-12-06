"""User agreement handling.

The bot must present the latest agreement to the user on the first
interaction.  The API exposes the agreement text and allows the user to
accept it, storing the acceptance timestamp.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from app.database import AsyncSession, get_session
from app.models import Agreement, User, UserAgreement
from app.routers.auth import get_current_user
from app.schemas import (
    AcceptAgreementRequest,
    AgreementResponse,
    AgreementStatusResponse,
)

router = APIRouter()


async def _get_latest(db: AsyncSession) -> Agreement | None:
    return await db.scalar(
        select(Agreement).order_by(Agreement.version.desc()).limit(1)
    )


@router.get("/", response_model=AgreementResponse)
async def get_latest_agreement(db: AsyncSession = Depends(get_session)):
    agreement = await _get_latest(db)
    if agreement is None:
        raise HTTPException(status_code=404, detail="No agreement found")
    return AgreementResponse.model_validate(agreement)


@router.get("/status", response_model=AgreementStatusResponse)
async def agreement_status(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    latest = await _get_latest(db)
    if latest is None:
        return AgreementStatusResponse(has_latest=False)

    accepted = await db.scalar(
        select(UserAgreement).where(
            UserAgreement.user_id == user.id,
            UserAgreement.agreement_id == latest.id,
        )
    )
    return AgreementStatusResponse(
        has_latest=accepted is not None,
        agreement_id=latest.id,
        version=latest.version,
    )


@router.post("/accept", status_code=status.HTTP_204_NO_CONTENT)
async def accept_agreement(
    req: AcceptAgreementRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    agreement = await db.scalar(
        select(Agreement).where(Agreement.id == req.agreement_id)
    )
    if agreement is None:
        raise HTTPException(status_code=404, detail="Agreement not found")

    latest = await _get_latest(db)
    if latest is None or latest.id != agreement.id:
        raise HTTPException(
            status_code=400,
            detail="Only the latest agreement version can be accepted",
        )

    existing = await db.scalar(
        select(UserAgreement).where(
            UserAgreement.user_id == user.id,
            UserAgreement.agreement_id == agreement.id,
        )
    )
    if existing is None:
        db.add(UserAgreement(user_id=user.id, agreement_id=agreement.id))
        await db.commit()
    return None