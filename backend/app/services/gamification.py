"""Server-side deterministic XP and duplicate-safe achievement service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.lms import (
    AchievementDefinition,
    CourseEnrollment,
    LearningAchievement,
    LessonProgress,
    ProjectSubmission,
    QuizAttempt,
    UserXPTransaction,
)
from app.models.roadmap import Roadmap


def award_xp_once(
    db: Session,
    user_id: UUID,
    *,
    event_key: str,
    event_type: str,
    xp_amount: int,
    description: str,
) -> bool:
    """Award XP strictly once per (user_id, event_key). Returns True if newly awarded."""
    existing = db.execute(
        select(UserXPTransaction.id).where(
            UserXPTransaction.user_id == user_id,
            UserXPTransaction.event_key == event_key,
        )
    ).scalar_one_or_none()
    if existing is not None:
        return False

    tx = UserXPTransaction(
        user_id=user_id,
        event_key=event_key,
        event_type=event_type,
        xp_amount=max(0, int(xp_amount)),
        description=description[:255],
    )
    try:
        with db.begin_nested():
            db.add(tx)
            db.flush()
        return True
    except IntegrityError:
        return False


def get_total_xp(db: Session, user_id: UUID) -> int:
    total = db.execute(
        select(func.coalesce(func.sum(UserXPTransaction.xp_amount), 0)).where(
            UserXPTransaction.user_id == user_id
        )
    ).scalar_one()
    return int(total or 0)


def check_and_award_achievements(db: Session, user_id: UUID) -> list[str]:
    """Evaluate achievement rules deterministically and award missing badges with bonus XP."""
    enrollments_count = db.execute(
        select(func.count(CourseEnrollment.id)).where(CourseEnrollment.user_id == user_id)
    ).scalar_one()
    completed_courses = db.execute(
        select(func.count(CourseEnrollment.id)).where(
            CourseEnrollment.user_id == user_id,
            CourseEnrollment.status == "completed",
        )
    ).scalar_one()
    completed_lessons = db.execute(
        select(func.count(LessonProgress.id)).where(
            LessonProgress.user_id == user_id,
            LessonProgress.is_completed.is_(True),
        )
    ).scalar_one()
    passed_quizzes = db.execute(
        select(func.count(QuizAttempt.id)).where(
            QuizAttempt.user_id == user_id,
            QuizAttempt.passed.is_(True),
        )
    ).scalar_one()
    submitted_projects = db.execute(
        select(func.count(ProjectSubmission.id)).where(ProjectSubmission.user_id == user_id)
    ).scalar_one()
    roadmaps_count = db.execute(
        select(func.count(Roadmap.id)).where(Roadmap.user_id == user_id)
    ).scalar_one()

    eligible_codes: list[str] = []
    if enrollments_count >= 1:
        eligible_codes.append("first_enrollment")
    if completed_lessons >= 1:
        eligible_codes.append("first_lesson")
    if completed_lessons >= 5:
        eligible_codes.append("five_lessons")
    if completed_courses >= 1:
        eligible_codes.append("first_course_complete")
    if passed_quizzes >= 1:
        eligible_codes.append("first_quiz_pass")
    if submitted_projects >= 1:
        eligible_codes.append("first_project")
    if roadmaps_count >= 1:
        eligible_codes.append("first_roadmap")

    if not eligible_codes:
        return []

    definitions = (
        db.execute(
            select(AchievementDefinition).where(AchievementDefinition.code.in_(eligible_codes))
        )
        .scalars()
        .all()
    )
    existing_ids = set(
        db.execute(
            select(LearningAchievement.achievement_id).where(LearningAchievement.user_id == user_id)
        )
        .scalars()
        .all()
    )

    newly_awarded: list[str] = []
    for ach in definitions:
        if ach.id in existing_ids:
            continue
        db.add(LearningAchievement(user_id=user_id, achievement_id=ach.id))
        award_xp_once(
            db,
            user_id,
            event_key=f"achievement:{ach.code}",
            event_type="achievement",
            xp_amount=ach.xp_bonus,
            description=f"Unlocked achievement: {ach.title}",
        )
        newly_awarded.append(ach.title)

    return newly_awarded


def compute_learning_streak_days(db: Session, user_id: UUID) -> int:
    """Calculate consecutive UTC days with real recorded learning activity (lessons, quizzes, or projects)."""
    lesson_dates = db.execute(
        select(LessonProgress.completed_at).where(LessonProgress.user_id == user_id)
    ).scalars().all()
    quiz_dates = db.execute(
        select(QuizAttempt.submitted_at).where(QuizAttempt.user_id == user_id)
    ).scalars().all()
    project_dates = db.execute(
        select(ProjectSubmission.submitted_at).where(ProjectSubmission.user_id == user_id)
    ).scalars().all()

    active_days = {dt.date() for dt in [*lesson_dates, *quiz_dates, *project_dates] if dt is not None}
    if not active_days:
        return 0

    today = datetime.now(timezone.utc).date()
    cursor = today if today in active_days else today - timedelta(days=1)
    if cursor not in active_days:
        return 0

    streak = 0
    while cursor in active_days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak
