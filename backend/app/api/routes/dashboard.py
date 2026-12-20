from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.assessment import CareerAssessment
from app.models.career import Career
from app.models.experience import Experience
from app.models.profile import Profile
from app.models.recommendation import Recommendation
from app.models.resume import Resume
from app.models.roadmap import Roadmap
from app.models.skill import UserSkill
from app.models.user import User
from app.schemas.auth import (
    DashboardAssessmentSummary,
    DashboardCounts,
    DashboardOverviewResponse,
    DashboardTopRecommendation,
    UserResponse,
)
from app.services.completion import compute_profile_completion

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview", response_model=DashboardOverviewResponse)
def get_dashboard_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardOverviewResponse:
    skills_count = db.execute(
        select(func.count(UserSkill.id)).where(UserSkill.user_id == current_user.id)
    ).scalar_one()
    experiences_count = db.execute(
        select(func.count(Experience.id)).where(Experience.user_id == current_user.id)
    ).scalar_one()
    resumes_count = db.execute(
        select(func.count(Resume.id)).where(Resume.user_id == current_user.id)
    ).scalar_one()
    recommendations_count = db.execute(
        select(func.count(Recommendation.id)).where(
            Recommendation.user_id == current_user.id,
            Recommendation.status == "active",
        )
    ).scalar_one()
    top_rec_row = db.execute(
        select(Recommendation)
        .options(selectinload(Recommendation.career))
        .where(
            Recommendation.user_id == current_user.id,
            Recommendation.status == "active",
        )
        .order_by(Recommendation.rank.asc(), Recommendation.match_score.desc())
        .limit(1)
    ).scalar_one_or_none()
    top_recommendation = (
        DashboardTopRecommendation(
            career_title=top_rec_row.career.title,
            domain=top_rec_row.career.domain,
            match_score=float(top_rec_row.match_score),
            readiness_level=top_rec_row.readiness_level or "Developing Fit",
            missing_skills_count=len(top_rec_row.missing_skills or []),
        )
        if top_rec_row is not None
        else None
    )
    roadmaps_count = db.execute(
        select(func.count(Roadmap.id)).where(Roadmap.user_id == current_user.id)
    ).scalar_one()
    available_careers_count = db.execute(select(func.count(Career.id))).scalar_one()

    profile = db.execute(
        select(Profile).where(Profile.user_id == current_user.id)
    ).scalar_one_or_none()
    assessment = db.execute(
        select(CareerAssessment).where(CareerAssessment.user_id == current_user.id)
    ).scalar_one_or_none()

    completion_percent, missing_sections = compute_profile_completion(
        profile=profile,
        skills_count=skills_count,
        experiences_count=experiences_count,
        assessment=assessment,
    )

    if assessment is None:
        assessment_summary = DashboardAssessmentSummary(
            exists=False,
            status="not_started",
            current_step=1,
            progress_percent=0,
            submitted_at=None,
        )
    else:
        assessment_summary = DashboardAssessmentSummary(
            exists=True,
            status=assessment.status,
            current_step=assessment.current_step,
            progress_percent=assessment.progress_percent,
            submitted_at=assessment.submitted_at,
        )

    return DashboardOverviewResponse(
        user=UserResponse.model_validate(current_user),
        counts=DashboardCounts(
            skills=skills_count,
            experiences=experiences_count,
            resumes=resumes_count,
            recommendations=recommendations_count,
            roadmaps=roadmaps_count,
            available_careers=available_careers_count,
        ),
        profile_completion_percent=completion_percent,
        missing_sections=missing_sections,
        assessment=assessment_summary,
        top_recommendation=top_recommendation,
        database_connected=True,
    )
