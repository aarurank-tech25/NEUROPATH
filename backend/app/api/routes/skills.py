from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.skill import Skill, UserSkill
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.profile import (
    SkillCatalogItem,
    UserSkillCreateRequest,
    UserSkillResponse,
    UserSkillUpdateRequest,
)

router = APIRouter(prefix="/skills", tags=["Skills"])


def _to_response(us: UserSkill) -> UserSkillResponse:
    return UserSkillResponse(
        id=us.id,
        skill_id=us.skill_id,
        name=us.skill.name,
        category=us.skill.category,
        proficiency_level=us.proficiency_level,
        years_experience=us.years_experience,
        source=us.source,
        created_at=us.created_at,
        updated_at=us.updated_at,
    )


@router.get("", response_model=list[UserSkillResponse])
def list_my_skills(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[UserSkillResponse]:
    rows = (
        db.execute(
            select(UserSkill)
            .options(selectinload(UserSkill.skill))
            .where(UserSkill.user_id == current_user.id)
            .join(Skill, UserSkill.skill_id == Skill.id)
            .order_by(Skill.category.asc(), Skill.name.asc())
        )
        .scalars()
        .all()
    )
    return [_to_response(row) for row in rows]


@router.get("/catalog", response_model=list[SkillCatalogItem])
def search_skill_catalog(
    q: str = Query(default="", max_length=80),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SkillCatalogItem]:
    _ = current_user  # require authentication
    stmt = select(Skill).order_by(Skill.name.asc()).limit(25)
    term = q.strip()
    if term:
        stmt = (
            select(Skill)
            .where(Skill.name.ilike(f"%{term}%"))
            .order_by(Skill.name.asc())
            .limit(25)
        )
    rows = db.execute(stmt).scalars().all()
    return [SkillCatalogItem.model_validate(row) for row in rows]


@router.post("", response_model=UserSkillResponse, status_code=status.HTTP_201_CREATED)
def add_user_skill(
    payload: UserSkillCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserSkillResponse:
    skill = db.execute(
        select(Skill).where(func.lower(Skill.name) == payload.name.lower())
    ).scalar_one_or_none()

    if skill is None:
        skill = Skill(name=payload.name, category=payload.category)
        db.add(skill)
        db.flush()

    existing = db.execute(
        select(UserSkill)
        .options(selectinload(UserSkill.skill))
        .where(
            UserSkill.user_id == current_user.id,
            UserSkill.skill_id == skill.id,
        )
    ).scalar_one_or_none()

    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"{skill.name} is already in your technical skills. Edit it instead.",
        )

    user_skill = UserSkill(
        user_id=current_user.id,
        skill_id=skill.id,
        proficiency_level=payload.proficiency_level,
        years_experience=payload.years_experience,
        source="manual",
    )
    db.add(user_skill)
    db.commit()

    created = db.execute(
        select(UserSkill)
        .options(selectinload(UserSkill.skill))
        .where(UserSkill.id == user_skill.id)
    ).scalar_one()
    return _to_response(created)


@router.patch("/{user_skill_id}", response_model=UserSkillResponse)
def update_user_skill(
    user_skill_id: UUID,
    payload: UserSkillUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserSkillResponse:
    user_skill = db.execute(
        select(UserSkill)
        .options(selectinload(UserSkill.skill))
        .where(
            UserSkill.id == user_skill_id,
            UserSkill.user_id == current_user.id,
        )
    ).scalar_one_or_none()

    if user_skill is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Skill record not found.",
        )

    provided = payload.model_fields_set
    if "proficiency_level" in provided and payload.proficiency_level is not None:
        user_skill.proficiency_level = payload.proficiency_level
    if "years_experience" in provided:
        user_skill.years_experience = payload.years_experience

    db.add(user_skill)
    db.commit()

    updated = db.execute(
        select(UserSkill)
        .options(selectinload(UserSkill.skill))
        .where(UserSkill.id == user_skill.id)
    ).scalar_one()
    return _to_response(updated)


@router.delete("/{user_skill_id}", response_model=MessageResponse)
def delete_user_skill(
    user_skill_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    user_skill = db.execute(
        select(UserSkill).where(
            UserSkill.id == user_skill_id,
            UserSkill.user_id == current_user.id,
        )
    ).scalar_one_or_none()

    if user_skill is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Skill record not found.",
        )

    db.delete(user_skill)
    db.commit()
    return MessageResponse(message="Skill removed.")
