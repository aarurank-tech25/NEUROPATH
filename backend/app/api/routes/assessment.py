from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.assessment import CareerAssessment
from app.models.profile import Profile
from app.models.user import User
from app.schemas.profile import (
    AssessmentResponse,
    AssessmentStepSaveRequest,
    AssessmentSubmitRequest,
)

router = APIRouter(prefix="/assessment", tags=["Career Assessment"])

STEP_KEYS: dict[int, str] = {
    1: "background",
    2: "technical_profile",
    3: "strengths_interests",
    4: "career_preferences",
    5: "goals_readiness",
}

TOTAL_STEPS = 5


def _serialize(user: User, assessment: CareerAssessment | None) -> AssessmentResponse:
    if assessment is None:
        return AssessmentResponse(
            exists=False,
            id=None,
            user_id=user.id,
            status="not_started",
            current_step=1,
            completed_steps=[],
            progress_percent=0,
            answers={},
            submitted_at=None,
            updated_at=None,
        )
    return AssessmentResponse(
        exists=True,
        id=assessment.id,
        user_id=assessment.user_id,
        status=assessment.status,
        current_step=assessment.current_step,
        completed_steps=sorted(set(int(s) for s in (assessment.completed_steps or []))),
        progress_percent=assessment.progress_percent,
        answers=dict(assessment.answers or {}),
        submitted_at=assessment.submitted_at,
        updated_at=assessment.updated_at,
    )


def _sanitize_step_data(data: dict[str, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    for key, value in data.items():
        clean_key = str(key).strip()
        if not clean_key or len(clean_key) > 80:
            continue
        if isinstance(value, str):
            cleaned[clean_key] = value.strip()
        elif isinstance(value, list):
            cleaned[clean_key] = [
                str(item).strip() for item in value if str(item).strip()
            ][:30]
        elif isinstance(value, (int, float, bool)) or value is None:
            cleaned[clean_key] = value
    return cleaned


@router.get("", response_model=AssessmentResponse)
def get_assessment(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssessmentResponse:
    assessment = db.execute(
        select(CareerAssessment).where(CareerAssessment.user_id == current_user.id)
    ).scalar_one_or_none()
    return _serialize(current_user, assessment)


@router.patch("/step", response_model=AssessmentResponse)
def save_assessment_step(
    payload: AssessmentStepSaveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssessmentResponse:
    assessment = db.execute(
        select(CareerAssessment).where(CareerAssessment.user_id == current_user.id)
    ).scalar_one_or_none()

    if assessment is None:
        assessment = CareerAssessment(
            user_id=current_user.id,
            status="in_progress",
            current_step=payload.step_number,
            completed_steps=[],
            progress_percent=0,
            answers={},
        )
        db.add(assessment)

    step_key = STEP_KEYS[payload.step_number]
    # Replace the dict reference so SQLAlchemy marks the JSONB column dirty.
    updated_answers = dict(assessment.answers or {})
    existing_section = dict(updated_answers.get(step_key, {}))
    existing_section.update(_sanitize_step_data(payload.data))
    updated_answers[step_key] = existing_section
    assessment.answers = updated_answers

    completed = set(int(s) for s in (assessment.completed_steps or []) if 1 <= int(s) <= TOTAL_STEPS)
    if payload.mark_completed:
        completed.add(payload.step_number)
    assessment.completed_steps = sorted(completed)
    assessment.progress_percent = int(round((len(completed) / TOTAL_STEPS) * 100))

    if payload.next_step is not None:
        assessment.current_step = payload.next_step
    elif payload.mark_completed and payload.step_number < TOTAL_STEPS:
        assessment.current_step = payload.step_number + 1
    else:
        assessment.current_step = payload.step_number

    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return _serialize(current_user, assessment)


@router.post("/submit", response_model=AssessmentResponse)
def submit_assessment(
    payload: AssessmentSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssessmentResponse:
    assessment = db.execute(
        select(CareerAssessment).where(CareerAssessment.user_id == current_user.id)
    ).scalar_one_or_none()

    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please complete the assessment steps before submitting.",
        )

    completed = set(int(s) for s in (assessment.completed_steps or []) if 1 <= int(s) <= TOTAL_STEPS)
    missing_steps = [step for step in range(1, TOTAL_STEPS + 1) if step not in completed]
    if missing_steps:
        labels = ", ".join(str(s) for s in missing_steps)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Please save and complete all assessment steps before submitting (missing step(s): {labels}).",
        )

    assessment.status = "completed"
    assessment.progress_percent = 100
    assessment.current_step = TOTAL_STEPS
    assessment.submitted_at = datetime.now(timezone.utc)
    db.add(assessment)

    profile = db.execute(
        select(Profile).where(Profile.user_id == current_user.id)
    ).scalar_one_or_none()
    if profile is not None:
        profile.onboarding_completed = True
        # Non-destructive optional fill: only populate empty profile fields.
        if payload.sync_empty_profile_fields:
            answers = assessment.answers or {}
            prefs = answers.get("career_preferences", {})
            goals = answers.get("goals_readiness", {})
            strengths = answers.get("strengths_interests", {})
            if not profile.preferred_domains and prefs.get("preferred_domains"):
                profile.preferred_domains = list(prefs["preferred_domains"])
            if not profile.work_style and prefs.get("work_arrangement"):
                profile.work_style = str(prefs["work_arrangement"])
            if not profile.target_role and prefs.get("target_roles"):
                roles = prefs["target_roles"]
                profile.target_role = roles[0] if isinstance(roles, list) and roles else str(roles)
            if not profile.career_goals and goals.get("one_year_goal"):
                profile.career_goals = str(goals["one_year_goal"])
            if not profile.interests and strengths.get("interests"):
                profile.interests = list(strengths["interests"])
        db.add(profile)

    db.commit()
    db.refresh(assessment)
    return _serialize(current_user, assessment)
