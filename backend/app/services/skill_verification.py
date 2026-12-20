"""Conservative, provenance-tracked skill proficiency updates from LMS achievements.

Distinction preserved via UserSkill.source:
  - manual / self_reported (user entered)
  - course_completed (capped at Level 3 — completing reading alone never grants expert)
  - assessment_verified (up to quiz target_proficiency_level, capped at Level 4)
  - project_verified (up to Level 4 when project completed/reviewed)
"""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.skill import Skill, UserSkill
from app.services.skill_dictionary import normalize_skill_name


def upgrade_skill_from_lms(
    db: Session,
    user_id: UUID,
    *,
    skill_id: UUID | None = None,
    skill_name: str | None = None,
    target_level: int,
    source: str,
) -> dict[str, str | int] | None:
    """Safely create or raise a user's skill level without ever lowering or auto-granting L5."""
    capped_target = max(1, min(4, int(target_level)))  # Never auto-grant expert (L5)

    skill: Skill | None = None
    if skill_id is not None:
        skill = db.execute(select(Skill).where(Skill.id == skill_id)).scalar_one_or_none()
    elif skill_name:
        canonical, category = normalize_skill_name(skill_name)
        skill = db.execute(
            select(Skill).where(func.lower(Skill.name) == canonical.lower())
        ).scalar_one_or_none()
        if skill is None:
            skill = Skill(name=canonical, category=category)
            db.add(skill)
            db.flush()

    if skill is None:
        return None

    existing = db.execute(
        select(UserSkill).where(
            UserSkill.user_id == user_id,
            UserSkill.skill_id == skill.id,
        )
    ).scalar_one_or_none()

    if existing is None:
        new_skill = UserSkill(
            user_id=user_id,
            skill_id=skill.id,
            proficiency_level=capped_target,
            source=source,
        )
        db.add(new_skill)
        db.flush()
        return {
            "skill": skill.name,
            "previous_level": 0,
            "new_level": capped_target,
            "source": source,
            "action": "added",
        }

    prev = int(existing.proficiency_level)
    if capped_target > prev:
        existing.proficiency_level = capped_target
        existing.source = source
        db.add(existing)
        db.flush()
        return {
            "skill": skill.name,
            "previous_level": prev,
            "new_level": capped_target,
            "source": source,
            "action": "upgraded",
        }

    # Even if level didn't increase, upgrade provenance tag for stronger verification
    if source in ("assessment_verified", "project_verified") and existing.source in ("manual", "course_completed"):
        existing.source = source
        db.add(existing)
        db.flush()
        return {
            "skill": skill.name,
            "previous_level": prev,
            "new_level": prev,
            "source": source,
            "action": "verified",
        }

    return None
