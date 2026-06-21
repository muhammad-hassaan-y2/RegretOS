from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.waitlist import WaitlistEntry
from app.schemas.waitlist import WaitlistCreate, WaitlistOut

router = APIRouter(tags=["waitlist"])


@router.post("/waitlist", response_model=WaitlistOut)
def create_waitlist_entry(payload: WaitlistCreate, db: Session = Depends(get_db)) -> WaitlistOut:
    entry = WaitlistEntry(
        name=payload.name.strip(),
        email=str(payload.email).lower(),
        school=payload.school.strip(),
        biggest_productivity_struggle=payload.biggest_productivity_struggle.strip(),
    )
    db.add(entry)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This email is already on the Regret OS waitlist.",
        ) from exc
    db.refresh(entry)
    return WaitlistOut.model_validate(entry)
