"""Transparent career-specific skill matching against PostgreSQL career_skills weights."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.career import Career, CareerSkill


def compute_career_match(
    career_id: Any,
    confirmed_skills: list[dict[str, str]],
    parsed_data: dict[str, Any],
    db: Session,
) -> dict[str, Any]:
    career = db.execute(
        select(Career)
        .options(selectinload(Career.career_skills).selectinload(CareerSkill.skill))
        .where(Career.id == career_id)
    ).scalar_one_or_none()
    if career is None:
        raise ValueError("Selected career not found.")

    resume_skill_map = {
        s["name"].strip().lower(): s["name"]
        for s in confirmed_skills
        if s.get("name", "").strip()
    }

    matching_skills: list[dict[str, Any]] = []
    missing_skills: list[dict[str, Any]] = []
    total_weight = 0.0
    matched_weight = 0.0

    for req in career.career_skills:
        skill_name = req.skill.name
        weight = float(req.importance_weight)
        total_weight += weight
        entry = {
            "name": skill_name,
            "category": req.skill.category,
            "is_core": req.is_core,
            "required_level": req.required_level,
            "importance_weight": weight,
        }
        if skill_name.lower() in resume_skill_map:
            matched_weight += weight
            matching_skills.append(entry)
        else:
            missing_skills.append(entry)

    matching_skills.sort(key=lambda s: (not s["is_core"], -s["importance_weight"], s["name"]))
    missing_skills.sort(key=lambda s: (not s["is_core"], -s["importance_weight"], s["name"]))

    coverage_percent = round((matched_weight / total_weight) * 100.0, 1) if total_weight > 0 else 0.0

    # Identify relevant projects by matching required career skills inside project descriptions
    required_names = [req.skill.name for req in career.career_skills]
    relevant_projects: list[dict[str, Any]] = []
    for proj in parsed_data.get("projects", []):
        blob = f"{proj.get('title', '')} {proj.get('description', '')}".lower()
        hits = [name for name in required_names if name.lower() in blob]
        if hits:
            relevant_projects.append({
                "title": proj.get("title", "Untitled Project"),
                "date_range": proj.get("date_range"),
                "matched_skills": sorted(set(hits)),
            })

    core_missing = [s["name"] for s in missing_skills if s["is_core"]]
    optional_missing = [s["name"] for s in missing_skills if not s["is_core"]]

    if coverage_percent >= 75 and len(core_missing) <= 1:
        readiness = "Ready to Apply"
        readiness_note = "Your confirmed resume skills cover most core requirements for this role."
    elif coverage_percent >= 50:
        readiness = "Moderately Ready"
        readiness_note = "Solid foundation; closing the highlighted core gaps will strengthen your fit."
    elif coverage_percent >= 25:
        readiness = "Developing Fit"
        readiness_note = "Good starting overlap; focus on building projects with the missing core skills."
    else:
        readiness = "Early Exploration"
        readiness_note = "Significant skill gaps remain relative to this career benchmark."

    recommendations: list[str] = []
    if core_missing:
        recommendations.append(
            f"Prioritize adding demonstrable experience in core skills: {', '.join(core_missing[:4])}."
        )
    if optional_missing:
        recommendations.append(
            f"To differentiate further, consider strengthening: {', '.join(optional_missing[:3])}."
        )
    if not relevant_projects and parsed_data.get("projects"):
        recommendations.append(
            f"Explicitly mention {career.title}-relevant tools inside your existing project descriptions."
        )
    elif not parsed_data.get("projects"):
        recommendations.append(
            f"Build 1–2 portfolio projects aligned with {career.title} to demonstrate applied proficiency."
        )
    if coverage_percent >= 75 and not core_missing:
        recommendations.append(
            "Tailor your summary and quantify outcomes from your matching projects before applying."
        )

    return {
        "career_id": str(career.id),
        "career_slug": career.slug,
        "career_title": career.title,
        "domain": career.domain,
        "match_score": coverage_percent,
        "skill_coverage_percent": coverage_percent,
        "matched_skill_count": len(matching_skills),
        "total_required_skills": len(career.career_skills),
        "readiness_level": readiness,
        "readiness_note": readiness_note,
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "relevant_projects": relevant_projects,
        "recommendations": recommendations,
        "methodology_note": (
            "Weighted coverage equals sum of importance weights for matched required skills divided by "
            "total required weight for the selected career."
        ),
    }
