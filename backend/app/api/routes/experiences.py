from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.experience import Experience
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.profile import (
    ExperienceCreateRequest,
    ExperienceResponse,
    ExperienceUpdateRequest,
)

router = APIRouter(prefix="/experiences", tags=["Experiences"])


@router.get("", response_model=list[ExperienceResponse])
def list_experiences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ExperienceResponse]:
    rows = (
        db.execute(
            select(Experience)
            .where(Experience.user_id == current_user.id)
            .order_by(Experience.is_current.desc(), Experience.start_date.desc())
        )
        .scalars()
        .all()
    )
    return [ExperienceResponse.model_validate(row) for row in rows]


@router.post("", response_model=ExperienceResponse, status_code=status.HTTP_201_CREATED)
def create_experience(
    payload: ExperienceCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExperienceResponse:
    experience = Experience(
        user_id=current_user.id,
        entry_type=payload.entry_type,
        organization=payload.organization,
        role_title=payload.role_title,
        location=payload.location.strip() if payload.location and payload.location.strip() else None,
        start_date=payload.start_date,
        end_date=None if payload.is_current else payload.end_date,
        is_current=payload.is_current,
        description=(
            payload.description.strip()
            if payload.description and payload.description.strip()
            else None
        ),
        highlights=payload.highlights,
    )
    db.add(experience)
    db.commit()
    db.refresh(experience)
    return ExperienceResponse.model_validate(experience)


@router.patch("/{experience_id}", response_model=ExperienceResponse)
def update_experience(
    experience_id: UUID,
    payload: ExperienceUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ExperienceResponse:
    experience = db.execute(
        select(Experience).where(
            Experience.id == experience_id,
            Experience.user_id == current_user.id,
        )
    ).scalar_one_or_none()

    if experience is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experience record not found.",
        )

    provided = payload.model_fields_set
    for field in ("entry_type", "organization", "role_title", "location", "start_date", "end_date", "is_current", "description", "highlights"):
        if field not in provided:
            continue
        value = getattr(payload, field)
        if isinstance(value, str) and field in ("location", "description"):
            stripped = value.strip()
            value = stripped if stripped else None
        setattr(experience, field, value)

    if experience.is_current:
        experience.end_date = None
    elif experience.end_date is not None and experience.end_date < experience.start_date:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="End date cannot be earlier than start date.",
        )

    db.add(experience)
    db.commit()
    db.refresh(experience)
    return ExperienceResponse.model_validate(experience)


@router.delete("/{experience_id}", response_model=MessageResponse)
def delete_experience(
    experience_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    experience = db.execute(
        select(Experience).where(
            Experience.id == experience_id,
            Experience.user_id == current_user.id,
        )
    ).scalar_one_or_none()

    if experience is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Experience record not found.",
        )

    db.delete(experience)
    db.commit()
    return MessageResponse(message="Experience record deleted.")
