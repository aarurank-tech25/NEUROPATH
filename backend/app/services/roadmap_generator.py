"""Personalized Learning Roadmap generator built directly on Phase 4 recommendations & skill gaps."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.career import Career, CareerSkill
from app.models.lms import Course, ProjectAssignment
from app.models.recommendation import Recommendation
from app.models.roadmap import Roadmap, RoadmapStep
from app.models.user import User
from app.services.recommendation_engine import gather_user_signals


def generate_personalized_roadmap(
    db: Session,
    user: User,
    *,
    career_id: UUID | None = None,
) -> Roadmap:
    """Create a structured beginner-to-advanced Roadmap in PostgreSQL using real gaps."""
    target_career: Career | None = None

    if career_id is not None:
        target_career = db.execute(
            select(Career)
            .options(selectinload(Career.career_skills).selectinload(CareerSkill.skill))
            .where(Career.id == career_id)
        ).scalar_one_or_none()
    else:
        top_rec = db.execute(
            select(Recommendation)
            .where(Recommendation.user_id == user.id, Recommendation.status == "active")
            .order_by(Recommendation.rank.asc(), Recommendation.match_score.desc())
            .limit(1)
        ).scalar_one_or_none()
        if top_rec is not None:
            target_career = db.execute(
                select(Career)
                .options(selectinload(Career.career_skills).selectinload(CareerSkill.skill))
                .where(Career.id == top_rec.career_id)
            ).scalar_one_or_none()

    if target_career is None:
        raise ValueError(
            "Select a target career or generate Phase 4 career recommendations first."
        )

    signals = gather_user_signals(user, db)

    # Identify missing & underdeveloped skills ordered by importance and gap size
    gaps: list[dict] = []
    for req in target_career.career_skills:
        skill_name = req.skill.name
        user_entry = signals.skills.get(skill_name.lower())
        current_lvl = int(user_entry["proficiency"]) if user_entry else 0
        required_lvl = int(req.required_level)
        gap = max(0, required_lvl - current_lvl)
        if gap > 0:
            gaps.append({
                "skill_id": req.skill_id,
                "name": skill_name,
                "is_core": req.is_core,
                "weight": float(req.importance_weight),
                "current_level": current_lvl,
                "required_level": required_lvl,
                "gap": gap,
            })

    gaps.sort(key=lambda g: (not g["is_core"], -g["weight"], -g["gap"], g["name"]))

    # Find relevant internal courses & projects
    courses = db.execute(select(Course).where(Course.is_published.is_(True))).scalars().all()
    projects = db.execute(select(ProjectAssignment)).scalars().all()

    total_hours = 0
    steps_to_add: list[RoadmapStep] = []
    order = 1

    for idx, g in enumerate(gaps):
        if g["is_core"] and g["current_level"] == 0:
            phase = "foundation"
            priority_label = "critical"
        elif g["is_core"]:
            phase = "intermediate"
            priority_label = "core"
        else:
            phase = "advanced"
            priority_label = "recommended"

        hours = max(8, g["gap"] * (10 if g["is_core"] else 7))
        total_hours += hours

        matched_course = next(
            (c for c in courses if any(t.lower() == g["name"].lower() for t in (c.skill_tags or []))),
            None,
        )
        desc = (
            f"Current proficiency: L{g['current_level']} → Target: L{g['required_level']} "
            f"(gap: {g['gap']} level(s))."
        )
        if matched_course:
            desc += f" Recommended NEUROPATH course: {matched_course.title}."

        steps_to_add.append(
            RoadmapStep(
                skill_id=g["skill_id"],
                step_order=order,
                title=f"Master {g['name']}",
                description=desc,
                resource_url=f"/learning/courses/{matched_course.id}" if matched_course else None,
                estimated_hours=hours,
                phase_level=phase,
                milestone_type="course" if matched_course else "skill",
                proficiency_gap=g["gap"],
                priority_label=priority_label,
                is_completed=False,
            )
        )
        order += 1

    # Add capstone project milestone matched to the target career
    career_project = next((p for p in projects if p.career_id == target_career.id), None)
    if career_project:
        total_hours += career_project.estimated_hours
        steps_to_add.append(
            RoadmapStep(
                skill_id=None,
                step_order=order,
                title=f"Capstone Project: {career_project.title}",
                description=career_project.description,
                resource_url="/learning/projects",
                estimated_hours=career_project.estimated_hours,
                phase_level="capstone",
                milestone_type="project",
                proficiency_gap=0,
                priority_label="milestone",
                is_completed=False,
            )
        )
        order += 1

    # If user already covers every skill at target level, add refinement milestones
    if not steps_to_add:
        steps_to_add.append(
            RoadmapStep(
                skill_id=None,
                step_order=1,
                title=f"Portfolio & Interview Readiness for {target_career.title}",
                description="All required skill benchmarks are currently met. Build quantified project case studies and pass verification quizzes.",
                resource_url="/learning/projects",
                estimated_hours=10,
                phase_level="capstone",
                milestone_type="project",
                proficiency_gap=0,
                priority_label="milestone",
                is_completed=False,
            )
        )
        total_hours = 10

    weeks = max(1, round(total_hours / 8))
    summary = (
        f"Personalized roadmap for {target_career.title}: addresses {len(gaps)} missing or "
        f"underdeveloped skill(s) across ~{total_hours} estimated study hours (~{weeks} week(s) at 8h/week)."
    )

    roadmap = Roadmap(
        user_id=user.id,
        career_id=target_career.id,
        title=f"{target_career.title} Learning Roadmap",
        summary=summary,
        target_duration_weeks=weeks,
        status="active",
        progress_percent=Decimal("0.00"),
    )
    roadmap.steps = steps_to_add
    db.add(roadmap)
    db.commit()
    db.refresh(roadmap)
    return roadmap
