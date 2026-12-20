from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.assessment import CareerAssessment
from app.models.experience import Experience
from app.models.profile import Profile
from app.models.skill import Skill, UserSkill
from app.models.user import User
from app.schemas.auth import ProfileResponse
from app.schemas.profile import (
    AssessmentSummary,
    ExperienceResponse,
    FullProfileResponse,
    ProfileUpdateRequest,
    UserSkillResponse,
)
from app.services.completion import compute_profile_completion

router = APIRouter(prefix="/profile", tags=["Profile"])


def _build_full_profile(user: User, db: Session) -> FullProfileResponse:
    profile = db.execute(
        select(Profile).where(Profile.user_id == user.id)
    ).scalar_one_or_none()
    if profile is None:
        profile = Profile(user_id=user.id, onboarding_completed=False)
        db.add(profile)
        db.commit()
        db.refresh(profile)

    user_skills = (
        db.execute(
            select(UserSkill)
            .options(selectinload(UserSkill.skill))
            .where(UserSkill.user_id == user.id)
            .join(Skill, UserSkill.skill_id == Skill.id)
            .order_by(Skill.category.asc(), Skill.name.asc())
        )
        .scalars()
        .all()
    )

    experiences = (
        db.execute(
            select(Experience)
            .where(Experience.user_id == user.id)
            .order_by(Experience.is_current.desc(), Experience.start_date.desc())
        )
        .scalars()
        .all()
    )

    assessment = db.execute(
        select(CareerAssessment).where(CareerAssessment.user_id == user.id)
    ).scalar_one_or_none()

    skills_payload = [
        UserSkillResponse(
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
        for us in user_skills
    ]

    experiences_payload = [ExperienceResponse.model_validate(exp) for exp in experiences]

    if assessment is None:
        assessment_summary = AssessmentSummary(
            exists=False,
            status="not_started",
            current_step=1,
            completed_steps=[],
            progress_percent=0,
            submitted_at=None,
        )
    else:
        assessment_summary = AssessmentSummary(
            exists=True,
            status=assessment.status,
            current_step=assessment.current_step,
            completed_steps=list(assessment.completed_steps or []),
            progress_percent=assessment.progress_percent,
            submitted_at=assessment.submitted_at,
        )

    completion_percent, missing_sections = compute_profile_completion(
        profile=profile,
        skills_count=len(skills_payload),
        experiences_count=len(experiences_payload),
        assessment=assessment,
    )

    return FullProfileResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        profile=ProfileResponse.model_validate(profile).model_dump(mode="json"),
        skills=skills_payload,
        experiences=experiences_payload,
        assessment=assessment_summary,
        completion_percent=completion_percent,
        missing_sections=missing_sections,
    )


@router.get("", response_model=FullProfileResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FullProfileResponse:
    return _build_full_profile(current_user, db)


@router.patch("", response_model=FullProfileResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FullProfileResponse:
    profile = db.execute(
        select(Profile).where(Profile.user_id == current_user.id)
    ).scalar_one_or_none()
    if profile is None:
        profile = Profile(user_id=current_user.id, onboarding_completed=False)
        db.add(profile)

    provided_fields = payload.model_fields_set

    if "full_name" in provided_fields and payload.full_name is not None:
        current_user.full_name = payload.full_name
        db.add(current_user)

    profile_fields = (
        "headline",
        "bio",
        "current_role",
        "target_role",
        "experience_years",
        "education_level",
        "location",
        "linkedin_url",
        "portfolio_url",
        "degree",
        "department",
        "college",
        "graduation_year",
        "cgpa",
        "soft_skills",
        "interests",
        "career_goals",
        "preferred_domains",
        "work_style",
    )

    for field in profile_fields:
        if field not in provided_fields:
            continue
        value = getattr(payload, field)
        if isinstance(value, str):
            stripped = value.strip()
            value = stripped if stripped else None
        setattr(profile, field, value)

    db.add(profile)
    db.commit()
    db.refresh(current_user)
    return _build_full_profile(current_user, db)
