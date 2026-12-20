from __future__ import annotations

from collections import OrderedDict
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.recommendation import Recommendation
from app.models.user import User
from app.schemas.recommendation import (
    CareerCompareResponse,
    RecommendationHistoryRun,
    RecommendationItemResponse,
    RecommendationRunResponse,
    WhatIfCareerDelta,
    WhatIfSimulateRequest,
    WhatIfSimulateResponse,
)
from app.services.recommendation_engine import (
    MODEL_VERSION,
    evaluate_all_careers,
    gather_user_signals,
)

router = APIRouter(prefix="/recommendations", tags=["Career Recommendations"])


def _row_to_item(row: Recommendation) -> RecommendationItemResponse:
    details = dict(row.details or {})
    return RecommendationItemResponse(
        id=row.id,
        run_id=row.run_id,
        rank=row.rank,
        career_id=row.career_id,
        career_slug=row.career.slug,
        career_title=row.career.title,
        domain=row.career.domain,
        experience_level=row.career.experience_level,
        growth_outlook=row.career.growth_outlook,
        description=row.career.description,
        match_score=float(row.match_score),
        readiness_level=row.readiness_level or details.get("readiness_level", "Early Exploration"),
        rationale=row.rationale or "",
        why_matches=list(details.get("why_matches", [])),
        factor_breakdown=dict(row.factor_breakdown or {}),
        matching_skills=list(row.matching_skills or []),
        missing_skills=list(row.missing_skills or []),
        relevant_projects=list(details.get("relevant_projects", [])),
        suggested_next_steps=list(details.get("suggested_next_steps", [])),
        estimated_learning_hours=int(details.get("estimated_learning_hours", 0)),
        learning_effort=str(details.get("learning_effort", "Moderate")),
        education_requirement=str(details.get("education_requirement", "")),
        required_proficiency_avg=float(details.get("required_proficiency_avg", 3.0)),
        model_version=row.model_version or MODEL_VERSION,
        status=row.status,
        generated_at=row.generated_at,
    )


def _eval_to_item(ev: dict, rank: int = 1) -> RecommendationItemResponse:
    return RecommendationItemResponse(
        id=None,
        run_id=None,
        rank=rank,
        career_id=UUID(ev["career_id"]),
        career_slug=ev["career_slug"],
        career_title=ev["career_title"],
        domain=ev["domain"],
        experience_level=ev["experience_level"],
        growth_outlook=ev["growth_outlook"],
        description=ev["description"],
        match_score=float(ev["match_score"]),
        readiness_level=ev["readiness_level"],
        rationale=ev["rationale"],
        why_matches=ev["why_matches"],
        factor_breakdown=ev["factor_breakdown"],
        matching_skills=ev["matching_skills"],
        missing_skills=ev["missing_skills"],
        relevant_projects=ev["relevant_projects"],
        suggested_next_steps=ev["suggested_next_steps"],
        estimated_learning_hours=ev["estimated_learning_hours"],
        learning_effort=ev["learning_effort"],
        education_requirement=ev["education_requirement"],
        required_proficiency_avg=ev["required_proficiency_avg"],
        model_version=MODEL_VERSION,
        status="preview",
        generated_at=None,
    )


@router.get("", response_model=RecommendationRunResponse)
def get_latest_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecommendationRunResponse:
    rows = (
        db.execute(
            select(Recommendation)
            .options(selectinload(Recommendation.career))
            .where(
                Recommendation.user_id == current_user.id,
                Recommendation.status == "active",
            )
            .order_by(Recommendation.rank.asc(), Recommendation.match_score.desc())
        )
        .scalars()
        .all()
    )

    if not rows:
        signals = gather_user_signals(current_user, db)
        return RecommendationRunResponse(
            has_recommendations=False,
            model_version=MODEL_VERSION,
            data_sources_used=signals.data_sources_used,
            recommendations=[],
        )

    first = rows[0]
    sources = list((first.details or {}).get("data_sources_used", []))
    return RecommendationRunResponse(
        has_recommendations=True,
        run_id=first.run_id,
        generated_at=first.generated_at,
        model_version=first.model_version or MODEL_VERSION,
        data_sources_used=sources,
        recommendations=[_row_to_item(r) for r in rows],
    )


@router.post("/generate", response_model=RecommendationRunResponse, status_code=status.HTTP_201_CREATED)
def generate_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecommendationRunResponse:
    evaluated, signals = evaluate_all_careers(current_user, db)
    if not evaluated:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No careers are indexed in the database yet.",
        )

    # Archive previous active recommendations so history is preserved
    previous_active = (
        db.execute(
            select(Recommendation).where(
                Recommendation.user_id == current_user.id,
                Recommendation.status == "active",
            )
        )
        .scalars()
        .all()
    )
    for old_row in previous_active:
        old_row.status = "archived"
        db.add(old_row)

    run_id = uuid4()
    now = datetime.now(timezone.utc)
    top_five = evaluated[:5]

    created_rows: list[Recommendation] = []
    for idx, item in enumerate(top_five, start=1):
        rec = Recommendation(
            user_id=current_user.id,
            career_id=UUID(item["career_id"]),
            run_id=run_id,
            rank=idx,
            match_score=Decimal(str(item["match_score"])),
            readiness_level=item["readiness_level"],
            rationale=item["rationale"],
            matching_skills=item["matching_skills"],
            missing_skills=item["missing_skills"],
            factor_breakdown=item["factor_breakdown"],
            details={
                "why_matches": item["why_matches"],
                "relevant_projects": item["relevant_projects"],
                "suggested_next_steps": item["suggested_next_steps"],
                "estimated_learning_hours": item["estimated_learning_hours"],
                "learning_effort": item["learning_effort"],
                "education_requirement": item["education_requirement"],
                "required_proficiency_avg": item["required_proficiency_avg"],
                "data_sources_used": signals.data_sources_used,
            },
            status="active",
            model_version=MODEL_VERSION,
            generated_at=now,
        )
        db.add(rec)
        created_rows.append(rec)

    db.commit()

    # Reload with career relationships
    saved = (
        db.execute(
            select(Recommendation)
            .options(selectinload(Recommendation.career))
            .where(
                Recommendation.user_id == current_user.id,
                Recommendation.run_id == run_id,
            )
            .order_by(Recommendation.rank.asc())
        )
        .scalars()
        .all()
    )

    return RecommendationRunResponse(
        has_recommendations=True,
        run_id=run_id,
        generated_at=now,
        model_version=MODEL_VERSION,
        data_sources_used=signals.data_sources_used,
        recommendations=[_row_to_item(r) for r in saved],
    )


@router.get("/history", response_model=list[RecommendationHistoryRun])
def get_recommendation_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[RecommendationHistoryRun]:
    rows = (
        db.execute(
            select(Recommendation)
            .options(selectinload(Recommendation.career))
            .where(Recommendation.user_id == current_user.id)
            .order_by(Recommendation.generated_at.desc(), Recommendation.rank.asc())
        )
        .scalars()
        .all()
    )

    grouped: OrderedDict[UUID, list[Recommendation]] = OrderedDict()
    for row in rows:
        grouped.setdefault(row.run_id, []).append(row)

    history: list[RecommendationHistoryRun] = []
    for run_id, items in grouped.items():
        first = items[0]
        history.append(
            RecommendationHistoryRun(
                run_id=run_id,
                generated_at=first.generated_at,
                status=first.status,
                top_career_title=first.career.title,
                top_match_score=float(first.match_score),
                items=[_row_to_item(i) for i in items],
            )
        )
    return history


@router.get("/compare", response_model=CareerCompareResponse)
def compare_careers(
    career_a: UUID = Query(...),
    career_b: UUID = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CareerCompareResponse:
    if career_a == career_b:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please select two different careers to compare.",
        )

    evaluated, _ = evaluate_all_careers(current_user, db)
    by_id = {ev["career_id"]: ev for ev in evaluated}
    ev_a = by_id.get(str(career_a))
    ev_b = by_id.get(str(career_b))
    if ev_a is None or ev_b is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or both selected careers were not found.",
        )

    req_a = {s["name"] for s in ev_a["matching_skills"] + ev_a["missing_skills"]}
    req_b = {s["name"] for s in ev_b["matching_skills"] + ev_b["missing_skills"]}

    diff = round(ev_a["match_score"] - ev_b["match_score"], 1)
    if diff > 0:
        choice = f"{ev_a['career_title']} is currently the stronger fit (+{abs(diff)} pts)."
    elif diff < 0:
        choice = f"{ev_b['career_title']} is currently the stronger fit (+{abs(diff)} pts)."
    else:
        choice = "Both careers currently have an equal overall match score."

    return CareerCompareResponse(
        career_a=_eval_to_item(ev_a, rank=1),
        career_b=_eval_to_item(ev_b, rank=2),
        shared_required_skills=sorted(req_a & req_b),
        unique_to_a=sorted(req_a - req_b),
        unique_to_b=sorted(req_b - req_a),
        score_difference=diff,
        recommended_choice=choice,
    )


@router.post("/simulate", response_model=WhatIfSimulateResponse)
def simulate_what_if(
    payload: WhatIfSimulateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WhatIfSimulateResponse:
    # Run baseline and simulated evaluations purely in memory (never mutates user DB data).
    baseline_list, _ = evaluate_all_careers(current_user, db)
    simulated_list, _ = evaluate_all_careers(
        current_user,
        db,
        hypothetical_skills=[s.model_dump() for s in payload.hypothetical_skills],
    )

    base_map = {item["career_id"]: item for item in baseline_list}
    deltas: list[WhatIfCareerDelta] = []
    for sim in simulated_list:
        base = base_map[sim["career_id"]]
        base_matched = {s["name"] for s in base["matching_skills"]}
        sim_matched = {s["name"] for s in sim["matching_skills"]}
        deltas.append(
            WhatIfCareerDelta(
                career_id=UUID(sim["career_id"]),
                career_title=sim["career_title"],
                domain=sim["domain"],
                baseline_score=base["match_score"],
                simulated_score=sim["match_score"],
                delta=round(sim["match_score"] - base["match_score"], 1),
                baseline_readiness=base["readiness_level"],
                simulated_readiness=sim["readiness_level"],
                baseline_missing_count=len(base["missing_skills"]),
                simulated_missing_count=len(sim["missing_skills"]),
                newly_matched_skills=sorted(sim_matched - base_matched),
            )
        )

    deltas.sort(key=lambda d: (-d.delta, -d.simulated_score, d.career_title))
    return WhatIfSimulateResponse(
        simulated_skills_applied=payload.hypothetical_skills,
        comparisons=deltas,
        persisted=False,
    )
