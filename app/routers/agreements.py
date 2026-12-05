"""User agreement handling.

The bot must present the latest agreement to the user on the first
interaction.  The API exposes the agreement text and allows the user to
accept it, storing the acceptance timestamp.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload

from app.database import AsyncSession, get_session
from app.models import Agreement, UserAgreement, User
from app.schemas import AgreementResponse, AcceptAgreementRequest
from app.routers.auth import get_current_user

router = APIRouter()


@router.get("/", response_model=AgreementResponse)
async def get_latest_agreement(db: AsyncSession = Depends(get_session)):
    res = await db.execute(
        select(Agreement).order_by(Agreement.version.desc()).limit(1)
    )
    agreement = res.scalar_one_or_none()
    if agreement is None:
        raise HTTPException(status_code=404, detail="No agreement found")
    return AgreementResponse.from_orm(agreement)


@router.post("/accept", status_code=status.HTTP_204_NO_CONTENT)
async def accept_agreement(
    req: AcceptAgreementRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    # Verify the agreement exists
    res = await db.execute(select(Agreement).where(Agreement.id == req.agreement_id))
    agreement = res.scalar_one_or_none()
    if agreement is None:
        raise HTTPException(status_code=404, detail="Agreement not found")
    # Insert user_agreement if not already present
    res = await db.execute(
        select(UserAgreement).where(and_(UserAgreement.user_id == user.id, UserAgreement.agreement_id == agreement.id))
    )
    exists = res.scalar_one_or_none()
    if not exists:
        ua = UserAgreement(user_id=user.id, agreement_id=agreement.id)
        db.add(ua)
        await db.commit()
    return None