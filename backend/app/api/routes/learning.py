from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.deps import get_current_user
from app.core.rate_limit import get_user_or_ip_key, limiter
from app.db.session import get_db
from app.models.career import Career
from app.models.lms import (
    AchievementDefinition,
    Course,
    CourseEnrollment,
    CourseModule,
    LearningAchievement,
    LearningPlannerSettings,
    LearningTask,
    Lesson,
    LessonProgress,
    ProjectAssignment,
    ProjectSubmission,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    UserXPTransaction,
)
from app.models.recommendation import Recommendation
from app.models.roadmap import Roadmap, RoadmapStep
from app.models.skill import Skill, UserSkill
from app.models.user import User
from app.schemas.learning import (
    AdminCourseCreateRequest,
    AssistantChatRequest,
    LearningTaskCreateRequest,
    LearningTaskUpdateRequest,
    PlannerSettingsUpdateRequest,
    ProjectSubmitRequest,
    QuizSubmitRequest,
    RoadmapGenerateRequest,
    RoadmapStepUpdateRequest,
)
from app.services.ai_assistant import generate_assistant_reply
from app.services.gamification import (
    award_xp_once,
    check_and_award_achievements,
    compute_learning_streak_days,
    get_total_xp,
)
from app.services.recommendation_engine import evaluate_all_careers
from app.services.roadmap_generator import generate_personalized_roadmap
from app.services.skill_verification import upgrade_skill_from_lms

router = APIRouter(prefix="/learning", tags=["Learning Management System"])
_settings = get_settings()


def _require_admin(current_user: User = Depends(get_current_user)) -> User:
    if (current_user.role or "student") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required for this action.",
        )
    return current_user


def _course_lesson_ids(course: Course) -> list[UUID]:
    ids: list[UUID] = []
    for mod in sorted(course.modules, key=lambda m: m.module_order):
        for lesson in sorted(mod.lessons, key=lambda l: l.lesson_order):
            ids.append(lesson.id)
    return ids


def _recalculate_enrollment_progress(db: Session, user_id: UUID, course: Course) -> tuple[CourseEnrollment | None, bool]:
    enrollment = db.execute(
        select(CourseEnrollment).where(
            CourseEnrollment.user_id == user_id,
            CourseEnrollment.course_id == course.id,
        )
    ).scalar_one_or_none()
    if enrollment is None:
        return None, False

    lesson_ids = _course_lesson_ids(course)
    if not lesson_ids:
        return enrollment, False

    completed_count = db.execute(
        select(func.count(LessonProgress.id)).where(
            LessonProgress.user_id == user_id,
            LessonProgress.lesson_id.in_(lesson_ids),
            LessonProgress.is_completed.is_(True),
        )
    ).scalar_one()

    pct = round((completed_count / len(lesson_ids)) * 100.0, 2)
    was_completed = enrollment.status == "completed"
    enrollment.progress_percent = Decimal(str(pct))

    newly_completed = False
    if completed_count >= len(lesson_ids):
        enrollment.status = "completed"
        if enrollment.completed_at is None:
            enrollment.completed_at = datetime.now(timezone.utc)
        if not was_completed:
            newly_completed = True
    elif completed_count > 0:
        enrollment.status = "in_progress"
    else:
        enrollment.status = "enrolled"

    db.add(enrollment)
    return enrollment, newly_completed


def _serialize_roadmap(roadmap: Roadmap) -> dict[str, Any]:
    return {
        "id": str(roadmap.id),
        "career_id": str(roadmap.career_id) if roadmap.career_id else None,
        "career_title": roadmap.career.title if roadmap.career else None,
        "title": roadmap.title,
        "summary": roadmap.summary,
        "target_duration_weeks": roadmap.target_duration_weeks,
        "status": roadmap.status,
        "progress_percent": float(roadmap.progress_percent),
        "created_at": roadmap.created_at.isoformat() if roadmap.created_at else None,
        "steps": [
            {
                "id": str(s.id),
                "step_order": s.step_order,
                "title": s.title,
                "description": s.description,
                "resource_url": s.resource_url,
                "estimated_hours": s.estimated_hours,
                "phase_level": s.phase_level,
                "milestone_type": s.milestone_type,
                "proficiency_gap": s.proficiency_gap,
                "priority_label": s.priority_label,
                "is_completed": s.is_completed,
                "completed_at": s.completed_at.isoformat() if s.completed_at else None,
            }
            for s in sorted(roadmap.steps, key=lambda x: x.step_order)
        ],
    }


def _compute_readiness_snapshot(user: User, db: Session) -> dict[str, Any] | None:
    """Compare latest persisted Phase 4 top match score against live recalculated score."""
    latest_rec = db.execute(
        select(Recommendation)
        .options(selectinload(Recommendation.career))
        .where(Recommendation.user_id == user.id, Recommendation.status == "active")
        .order_by(Recommendation.rank.asc(), Recommendation.match_score.desc())
        .limit(1)
    ).scalar_one_or_none()

    evaluated, _ = evaluate_all_careers(user, db)
    if not evaluated:
        return None

    if latest_rec is not None:
        live = next(
            (e for e in evaluated if e["career_id"] == str(latest_rec.career_id)),
            evaluated[0],
        )
        baseline_score = float(latest_rec.match_score)
        live_score = float(live["match_score"])
        return {
            "career_id": str(latest_rec.career_id),
            "career_title": latest_rec.career.title,
            "baseline_score": baseline_score,
            "current_score": live_score,
            "delta": round(live_score - baseline_score, 1),
            "baseline_readiness": latest_rec.readiness_level or "Developing Fit",
            "current_readiness": live["readiness_level"],
            "missing_skills": [s["name"] for s in live["missing_skills"][:6]],
        }

    top = evaluated[0]
    return {
        "career_id": top["career_id"],
        "career_title": top["career_title"],
        "baseline_score": float(top["match_score"]),
        "current_score": float(top["match_score"]),
        "delta": 0.0,
        "baseline_readiness": top["readiness_level"],
        "current_readiness": top["readiness_level"],
        "missing_skills": [s["name"] for s in top["missing_skills"][:6]],
    }


# ---------- Dashboard ----------
@router.get("/dashboard")
def get_learning_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    enrollments = (
        db.execute(
            select(CourseEnrollment)
            .options(selectinload(CourseEnrollment.course).selectinload(Course.modules).selectinload(CourseModule.lessons))
            .where(CourseEnrollment.user_id == current_user.id)
            .order_by(CourseEnrollment.updated_at.desc())
        )
        .scalars()
        .all()
    )

    completed_lessons = db.execute(
        select(func.count(LessonProgress.id)).where(
            LessonProgress.user_id == current_user.id,
            LessonProgress.is_completed.is_(True),
        )
    ).scalar_one()
    passed_quizzes = db.execute(
        select(func.count(QuizAttempt.id)).where(
            QuizAttempt.user_id == current_user.id,
            QuizAttempt.passed.is_(True),
        )
    ).scalar_one()
    submitted_projects = db.execute(
        select(func.count(ProjectSubmission.id)).where(
            ProjectSubmission.user_id == current_user.id,
        )
    ).scalar_one()
    achievements_count = db.execute(
        select(func.count(LearningAchievement.id)).where(
            LearningAchievement.user_id == current_user.id,
        )
    ).scalar_one()
    active_roadmap = db.execute(
        select(Roadmap)
        .options(selectinload(Roadmap.career), selectinload(Roadmap.steps))
        .where(Roadmap.user_id == current_user.id, Roadmap.status == "active")
        .order_by(Roadmap.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    total_xp = get_total_xp(db, current_user.id)
    streak = compute_learning_streak_days(db, current_user.id)
    completed_courses = sum(1 for e in enrollments if e.status == "completed")
    avg_progress = (
        round(sum(float(e.progress_percent) for e in enrollments) / len(enrollments), 1)
        if enrollments
        else 0.0
    )

    return {
        "metrics": {
            "total_xp": total_xp,
            "streak_days": streak,
            "enrolled_courses": len(enrollments),
            "completed_courses": completed_courses,
            "completed_lessons": completed_lessons,
            "passed_quizzes": passed_quizzes,
            "submitted_projects": submitted_projects,
            "achievements_unlocked": achievements_count,
            "average_course_progress": avg_progress,
        },
        "active_roadmap": _serialize_roadmap(active_roadmap) if active_roadmap else None,
        "readiness_snapshot": _compute_readiness_snapshot(current_user, db),
        "recent_enrollments": [
            {
                "id": str(e.id),
                "course_id": str(e.course_id),
                "course_title": e.course.title,
                "category": e.course.category,
                "difficulty": e.course.difficulty,
                "status": e.status,
                "progress_percent": float(e.progress_percent),
                "last_lesson_id": str(e.last_lesson_id) if e.last_lesson_id else None,
            }
            for e in enrollments[:4]
        ],
    }


# ---------- Courses & Enrollments ----------
@router.get("/courses")
def list_courses(
    q: str = Query(default="", max_length=120),
    category: str = Query(default="", max_length=100),
    difficulty: str = Query(default="", max_length=40),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    stmt = (
        select(Course)
        .options(selectinload(Course.modules).selectinload(CourseModule.lessons), selectinload(Course.career))
        .where(Course.is_published.is_(True))
    )
    if category.strip():
        stmt = stmt.where(Course.category == category.strip())
    if difficulty.strip():
        stmt = stmt.where(Course.difficulty == difficulty.strip().lower())
    if q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(Course.title.ilike(term) | Course.description.ilike(term))

    all_rows = db.execute(stmt.order_by(Course.title.asc())).scalars().all()
    total = len(all_rows)
    start = (page - 1) * page_size
    page_rows = all_rows[start : start + page_size]

    user_enrollments = {
        e.course_id: e
        for e in db.execute(
            select(CourseEnrollment).where(CourseEnrollment.user_id == current_user.id)
        )
        .scalars()
        .all()
    }

    categories = sorted(
        db.execute(select(Course.category).where(Course.is_published.is_(True)).distinct())
        .scalars()
        .all()
    )

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "categories": categories,
        "items": [
            {
                "id": str(c.id),
                "slug": c.slug,
                "title": c.title,
                "category": c.category,
                "difficulty": c.difficulty,
                "source_type": c.source_type,
                "provider_name": c.provider_name,
                "external_url": c.external_url,
                "description": c.description,
                "skill_tags": list(c.skill_tags or []),
                "estimated_hours": c.estimated_hours,
                "career_title": c.career.title if c.career else None,
                "module_count": len(c.modules),
                "lesson_count": sum(len(m.lessons) for m in c.modules),
                "is_enrolled": c.id in user_enrollments,
                "enrollment_status": user_enrollments[c.id].status if c.id in user_enrollments else None,
                "progress_percent": float(user_enrollments[c.id].progress_percent) if c.id in user_enrollments else 0.0,
            }
            for c in page_rows
        ],
    }


@router.post("/courses", status_code=status.HTTP_201_CREATED)
def admin_create_course(
    payload: AdminCourseCreateRequest,
    admin_user: User = Depends(_require_admin),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ = admin_user
    exists = db.execute(select(Course.id).where(Course.slug == payload.slug)).scalar_one_or_none()
    if exists is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Course slug already exists.")
    course = Course(
        slug=payload.slug.strip(),
        title=payload.title.strip(),
        category=payload.category.strip(),
        difficulty=payload.difficulty,
        description=payload.description.strip(),
        source_type=payload.source_type,
        provider_name=payload.provider_name.strip(),
        external_url=payload.external_url.strip() if payload.external_url else None,
        estimated_hours=payload.estimated_hours,
        skill_tags=payload.skill_tags,
        learning_objectives=payload.learning_objectives,
        prerequisites=payload.prerequisites,
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return {"id": str(course.id), "slug": course.slug, "title": course.title}


@router.get("/courses/{course_id}")
def get_course_detail(
    course_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    course = db.execute(
        select(Course)
        .options(
            selectinload(Course.career),
            selectinload(Course.modules).selectinload(CourseModule.lessons).selectinload(Lesson.skill),
        )
        .where(Course.id == course_id, Course.is_published.is_(True))
    ).scalar_one_or_none()
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found.")

    enrollment = db.execute(
        select(CourseEnrollment).where(
            CourseEnrollment.user_id == current_user.id,
            CourseEnrollment.course_id == course.id,
        )
    ).scalar_one_or_none()

    lesson_ids = _course_lesson_ids(course)
    completed_ids = set(
        db.execute(
            select(LessonProgress.lesson_id).where(
                LessonProgress.user_id == current_user.id,
                LessonProgress.lesson_id.in_(lesson_ids) if lesson_ids else False,
                LessonProgress.is_completed.is_(True),
            )
        )
        .scalars()
        .all()
    )

    quizzes = (
        db.execute(select(Quiz).where(Quiz.course_id == course.id))
        .scalars()
        .all()
    )

    return {
        "id": str(course.id),
        "slug": course.slug,
        "title": course.title,
        "category": course.category,
        "difficulty": course.difficulty,
        "source_type": course.source_type,
        "provider_name": course.provider_name,
        "external_url": course.external_url,
        "description": course.description,
        "learning_objectives": list(course.learning_objectives or []),
        "prerequisites": list(course.prerequisites or []),
        "skill_tags": list(course.skill_tags or []),
        "estimated_hours": course.estimated_hours,
        "career_title": course.career.title if course.career else None,
        "enrollment": {
            "id": str(enrollment.id),
            "status": enrollment.status,
            "progress_percent": float(enrollment.progress_percent),
            "last_lesson_id": str(enrollment.last_lesson_id) if enrollment.last_lesson_id else None,
            "enrolled_at": enrollment.enrolled_at.isoformat(),
            "completed_at": enrollment.completed_at.isoformat() if enrollment.completed_at else None,
        }
        if enrollment
        else None,
        "modules": [
            {
                "id": str(m.id),
                "module_order": m.module_order,
                "title": m.title,
                "description": m.description,
                "lessons": [
                    {
                        "id": str(l.id),
                        "lesson_order": l.lesson_order,
                        "title": l.title,
                        "content_type": l.content_type,
                        "content_markdown": l.content_markdown,
                        "code_example": l.code_example,
                        "practical_exercise": l.practical_exercise,
                        "video_url": l.video_url,
                        "reference_links": list(l.reference_links or []),
                        "estimated_minutes": l.estimated_minutes,
                        "xp_reward": l.xp_reward,
                        "skill_name": l.skill.name if l.skill else None,
                        "is_completed": l.id in completed_ids,
                    }
                    for l in sorted(m.lessons, key=lambda x: x.lesson_order)
                ],
            }
            for m in sorted(course.modules, key=lambda x: x.module_order)
        ],
        "quizzes": [
            {
                "id": str(q.id),
                "title": q.title,
                "difficulty": q.difficulty,
                "passing_score": q.passing_score,
                "xp_reward": q.xp_reward,
            }
            for q in quizzes
        ],
    }


@router.post("/courses/{course_id}/enroll", status_code=status.HTTP_201_CREATED)
def enroll_in_course(
    course_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    course = db.execute(
        select(Course).where(Course.id == course_id, Course.is_published.is_(True))
    ).scalar_one_or_none()
    if course is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found.")

    existing = db.execute(
        select(CourseEnrollment).where(
            CourseEnrollment.user_id == current_user.id,
            CourseEnrollment.course_id == course.id,
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You are already enrolled in this course.",
        )

    enrollment = CourseEnrollment(
        user_id=current_user.id,
        course_id=course.id,
        status="enrolled",
        progress_percent=Decimal("0.00"),
    )
    db.add(enrollment)
    db.flush()

    unlocked = check_and_award_achievements(db, current_user.id)
    db.commit()
    db.refresh(enrollment)
    return {
        "id": str(enrollment.id),
        "course_id": str(enrollment.course_id),
        "status": enrollment.status,
        "progress_percent": float(enrollment.progress_percent),
        "enrolled_at": enrollment.enrolled_at.isoformat(),
        "new_achievements": unlocked,
    }


@router.get("/enrollments")
def list_my_enrollments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = (
        db.execute(
            select(CourseEnrollment)
            .options(selectinload(CourseEnrollment.course).selectinload(Course.modules).selectinload(CourseModule.lessons))
            .where(CourseEnrollment.user_id == current_user.id)
            .order_by(CourseEnrollment.updated_at.desc())
        )
        .scalars()
        .all()
    )
    return [
        {
            "id": str(e.id),
            "course_id": str(e.course_id),
            "course_title": e.course.title,
            "category": e.course.category,
            "difficulty": e.course.difficulty,
            "estimated_hours": e.course.estimated_hours,
            "lesson_count": sum(len(m.lessons) for m in e.course.modules),
            "status": e.status,
            "progress_percent": float(e.progress_percent),
            "last_lesson_id": str(e.last_lesson_id) if e.last_lesson_id else None,
            "enrolled_at": e.enrolled_at.isoformat(),
            "completed_at": e.completed_at.isoformat() if e.completed_at else None,
        }
        for e in rows
    ]


# ---------- Lessons ----------
@router.post("/lessons/{lesson_id}/complete")
def complete_lesson(
    lesson_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    lesson = db.execute(
        select(Lesson)
        .options(
            selectinload(Lesson.module)
            .selectinload(CourseModule.course)
            .selectinload(Course.modules)
            .selectinload(CourseModule.lessons),
            selectinload(Lesson.skill),
        )
        .where(Lesson.id == lesson_id)
    ).scalar_one_or_none()
    if lesson is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lesson not found.")

    course = lesson.module.course

    # Ensure enrolled before recording completion
    enrollment = db.execute(
        select(CourseEnrollment).where(
            CourseEnrollment.user_id == current_user.id,
            CourseEnrollment.course_id == course.id,
        )
    ).scalar_one_or_none()
    if enrollment is None:
        enrollment = CourseEnrollment(
            user_id=current_user.id,
            course_id=course.id,
            status="in_progress",
            progress_percent=Decimal("0.00"),
        )
        db.add(enrollment)
        db.flush()

    progress = db.execute(
        select(LessonProgress).where(
            LessonProgress.user_id == current_user.id,
            LessonProgress.lesson_id == lesson.id,
        )
    ).scalar_one_or_none()

    already_completed = progress is not None and progress.is_completed
    if progress is None:
        progress = LessonProgress(
            user_id=current_user.id,
            lesson_id=lesson.id,
            is_completed=True,
            completed_at=datetime.now(timezone.utc),
        )
        db.add(progress)
    else:
        progress.is_completed = True
        db.add(progress)

    enrollment.last_lesson_id = lesson.id
    db.flush()

    xp_awarded = 0
    if not already_completed:
        if award_xp_once(
            db,
            current_user.id,
            event_key=f"lesson:{lesson.id}",
            event_type="lesson_complete",
            xp_amount=lesson.xp_reward,
            description=f"Completed lesson: {lesson.title}",
        ):
            xp_awarded += lesson.xp_reward

    updated_enrollment, course_newly_completed = _recalculate_enrollment_progress(db, current_user.id, course)
    skill_updates: list[dict[str, Any]] = []

    if course_newly_completed:
        if award_xp_once(
            db,
            current_user.id,
            event_key=f"course_complete:{course.id}",
            event_type="course_complete",
            xp_amount=100,
            description=f"Completed course: {course.title}",
        ):
            xp_awarded += 100

        # Course completion grants conservative Level 3 (never expert Level 5)
        for tag in course.skill_tags or []:
            change = upgrade_skill_from_lms(
                db,
                current_user.id,
                skill_name=tag,
                target_level=3,
                source="course_completed",
            )
            if change:
                skill_updates.append(change)

    unlocked = check_and_award_achievements(db, current_user.id)
    db.commit()

    return {
        "lesson_id": str(lesson.id),
        "course_id": str(course.id),
        "is_completed": True,
        "already_completed": already_completed,
        "course_progress_percent": float(updated_enrollment.progress_percent) if updated_enrollment else 0.0,
        "course_status": updated_enrollment.status if updated_enrollment else "in_progress",
        "xp_awarded": xp_awarded,
        "total_xp": get_total_xp(db, current_user.id),
        "skill_updates": skill_updates,
        "new_achievements": unlocked,
    }


# ---------- Personalized Roadmaps ----------
@router.get("/roadmaps")
def list_roadmaps(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = (
        db.execute(
            select(Roadmap)
            .options(selectinload(Roadmap.career), selectinload(Roadmap.steps))
            .where(Roadmap.user_id == current_user.id)
            .order_by(Roadmap.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [_serialize_roadmap(r) for r in rows]


@router.post("/roadmaps/generate", status_code=status.HTTP_201_CREATED)
def create_roadmap(
    payload: RoadmapGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        roadmap = generate_personalized_roadmap(db, current_user, career_id=payload.career_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    award_xp_once(
        db,
        current_user.id,
        event_key=f"roadmap:{roadmap.id}",
        event_type="roadmap_generated",
        xp_amount=25,
        description=f"Generated roadmap: {roadmap.title}",
    )
    unlocked = check_and_award_achievements(db, current_user.id)
    db.commit()

    loaded = db.execute(
        select(Roadmap)
        .options(selectinload(Roadmap.career), selectinload(Roadmap.steps))
        .where(Roadmap.id == roadmap.id)
    ).scalar_one()
    result = _serialize_roadmap(loaded)
    result["new_achievements"] = unlocked
    return result


@router.get("/roadmaps/{roadmap_id}")
def get_roadmap(
    roadmap_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    roadmap = db.execute(
        select(Roadmap)
        .options(selectinload(Roadmap.career), selectinload(Roadmap.steps))
        .where(Roadmap.id == roadmap_id, Roadmap.user_id == current_user.id)
    ).scalar_one_or_none()
    if roadmap is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found.")
    return _serialize_roadmap(roadmap)


@router.patch("/roadmaps/steps/{step_id}")
def toggle_roadmap_step(
    step_id: UUID,
    payload: RoadmapStepUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    step = db.execute(
        select(RoadmapStep)
        .options(selectinload(RoadmapStep.roadmap).selectinload(Roadmap.steps))
        .join(Roadmap, RoadmapStep.roadmap_id == Roadmap.id)
        .where(RoadmapStep.id == step_id, Roadmap.user_id == current_user.id)
    ).scalar_one_or_none()
    if step is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap step not found.")

    step.is_completed = payload.is_completed
    step.completed_at = datetime.now(timezone.utc) if payload.is_completed else None
    db.add(step)

    roadmap = step.roadmap
    total_steps = len(roadmap.steps)
    done_steps = sum(1 for s in roadmap.steps if s.is_completed)
    pct = round((done_steps / total_steps) * 100.0, 2) if total_steps else 0.0
    roadmap.progress_percent = Decimal(str(pct))
    roadmap.status = "completed" if done_steps >= total_steps and total_steps > 0 else "active"
    db.add(roadmap)

    if payload.is_completed:
        award_xp_once(
            db,
            current_user.id,
            event_key=f"roadmap_step:{step.id}",
            event_type="roadmap_milestone",
            xp_amount=20,
            description=f"Completed milestone: {step.title}",
        )

    db.commit()
    return {
        "step_id": str(step.id),
        "is_completed": step.is_completed,
        "roadmap_progress_percent": float(roadmap.progress_percent),
        "roadmap_status": roadmap.status,
    }


# ---------- Quizzes & Assessments ----------
@router.get("/quizzes")
def list_quizzes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    quizzes = (
        db.execute(
            select(Quiz)
            .options(selectinload(Quiz.course), selectinload(Quiz.skill), selectinload(Quiz.questions))
            .order_by(Quiz.title.asc())
        )
        .scalars()
        .all()
    )
    attempts = (
        db.execute(
            select(QuizAttempt)
            .where(QuizAttempt.user_id == current_user.id)
            .order_by(QuizAttempt.submitted_at.desc())
        )
        .scalars()
        .all()
    )
    by_quiz: dict[UUID, list[QuizAttempt]] = {}
    for a in attempts:
        by_quiz.setdefault(a.quiz_id, []).append(a)

    return [
        {
            "id": str(q.id),
            "slug": q.slug,
            "title": q.title,
            "description": q.description,
            "course_title": q.course.title if q.course else None,
            "skill_name": q.skill.name if q.skill else None,
            "difficulty": q.difficulty,
            "passing_score": q.passing_score,
            "xp_reward": q.xp_reward,
            "question_count": len(q.questions),
            "attempt_count": len(by_quiz.get(q.id, [])),
            "best_score": max((float(a.score_percent) for a in by_quiz.get(q.id, [])), default=None),
            "passed": any(a.passed for a in by_quiz.get(q.id, [])),
        }
        for q in quizzes
    ]


@router.get("/quizzes/{quiz_id}")
def get_quiz_for_attempt(
    quiz_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return quiz questions WITHOUT exposing `is_correct` or answer explanations before submission."""
    quiz = db.execute(
        select(Quiz)
        .options(
            selectinload(Quiz.skill),
            selectinload(Quiz.questions).selectinload(QuizQuestion.options),
        )
        .where(Quiz.id == quiz_id)
    ).scalar_one_or_none()
    if quiz is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found.")

    attempts = (
        db.execute(
            select(QuizAttempt)
            .where(QuizAttempt.user_id == current_user.id, QuizAttempt.quiz_id == quiz.id)
            .order_by(QuizAttempt.submitted_at.desc())
            .limit(10)
        )
        .scalars()
        .all()
    )

    return {
        "id": str(quiz.id),
        "title": quiz.title,
        "description": quiz.description,
        "skill_name": quiz.skill.name if quiz.skill else None,
        "difficulty": quiz.difficulty,
        "passing_score": quiz.passing_score,
        "xp_reward": quiz.xp_reward,
        "questions": [
            {
                "id": str(q.id),
                "question_order": q.question_order,
                "question_type": q.question_type,
                "prompt": q.prompt,
                "points": q.points,
                "options": [
                    {
                        "id": str(o.id),
                        "option_order": o.option_order,
                        "option_text": o.option_text,
                        # Intentionally omits `is_correct`
                    }
                    for o in sorted(q.options, key=lambda x: x.option_order)
                ],
            }
            for q in sorted(quiz.questions, key=lambda x: x.question_order)
        ],
        "attempt_history": [
            {
                "id": str(a.id),
                "score_percent": float(a.score_percent),
                "earned_points": a.earned_points,
                "total_points": a.total_points,
                "passed": a.passed,
                "submitted_at": a.submitted_at.isoformat(),
            }
            for a in attempts
        ],
    }


@router.post("/quizzes/{quiz_id}/submit")
def submit_quiz_attempt(
    quiz_id: UUID,
    payload: QuizSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    quiz = db.execute(
        select(Quiz)
        .options(
            selectinload(Quiz.skill),
            selectinload(Quiz.questions).selectinload(QuizQuestion.options),
        )
        .where(Quiz.id == quiz_id)
    ).scalar_one_or_none()
    if quiz is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found.")

    total_points = sum(q.points for q in quiz.questions)
    earned_points = 0
    breakdown: list[dict[str, Any]] = []
    normalized_answers: dict[str, list[str]] = {}

    for q in sorted(quiz.questions, key=lambda x: x.question_order):
        selected_ids = {str(oid) for oid in payload.answers.get(str(q.id), [])}
        normalized_answers[str(q.id)] = sorted(selected_ids)
        correct_ids = {str(o.id) for o in q.options if o.is_correct}
        is_correct = selected_ids == correct_ids
        if is_correct:
            earned_points += q.points

        breakdown.append({
            "question_id": str(q.id),
            "prompt": q.prompt,
            "is_correct": is_correct,
            "points_earned": q.points if is_correct else 0,
            "points_possible": q.points,
            "selected_option_ids": sorted(selected_ids),
            "correct_option_ids": sorted(correct_ids),
            "explanation": q.explanation,
        })

    score_pct = round((earned_points / total_points) * 100.0, 2) if total_points else 0.0
    passed = score_pct >= quiz.passing_score

    attempt = QuizAttempt(
        user_id=current_user.id,
        quiz_id=quiz.id,
        score_percent=Decimal(str(score_pct)),
        earned_points=earned_points,
        total_points=total_points,
        passed=passed,
        answers=normalized_answers,
        results_breakdown=breakdown,
        submitted_at=datetime.now(timezone.utc),
    )
    db.add(attempt)
    db.flush()

    xp_awarded = 0
    skill_update = None
    if passed:
        if award_xp_once(
            db,
            current_user.id,
            event_key=f"quiz_pass:{quiz.id}",
            event_type="quiz_passed",
            xp_amount=quiz.xp_reward,
            description=f"Passed assessment: {quiz.title}",
        ):
            xp_awarded = quiz.xp_reward

        if quiz.skill_id is not None:
            skill_update = upgrade_skill_from_lms(
                db,
                current_user.id,
                skill_id=quiz.skill_id,
                target_level=min(4, quiz.target_proficiency_level),
                source="assessment_verified",
            )

    unlocked = check_and_award_achievements(db, current_user.id)
    db.commit()
    db.refresh(attempt)

    return {
        "attempt_id": str(attempt.id),
        "quiz_id": str(quiz.id),
        "score_percent": score_pct,
        "earned_points": earned_points,
        "total_points": total_points,
        "passing_score": quiz.passing_score,
        "passed": passed,
        "xp_awarded": xp_awarded,
        "skill_update": skill_update,
        "new_achievements": unlocked,
        "breakdown": breakdown,
    }


# ---------- Practical Projects ----------
@router.get("/projects")
def list_projects(
    career_id: UUID | None = Query(default=None),
    difficulty: str = Query(default="", max_length=40),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    stmt = select(ProjectAssignment).options(selectinload(ProjectAssignment.career))
    if career_id is not None:
        stmt = stmt.where(ProjectAssignment.career_id == career_id)
    if difficulty.strip():
        stmt = stmt.where(ProjectAssignment.difficulty == difficulty.strip().lower())

    projects = db.execute(stmt.order_by(ProjectAssignment.difficulty.asc(), ProjectAssignment.title.asc())).scalars().all()
    submissions = {
        s.project_id: s
        for s in db.execute(
            select(ProjectSubmission).where(ProjectSubmission.user_id == current_user.id)
        )
        .scalars()
        .all()
    }

    return [
        {
            "id": str(p.id),
            "slug": p.slug,
            "career_id": str(p.career_id) if p.career_id else None,
            "career_title": p.career.title if p.career else None,
            "title": p.title,
            "difficulty": p.difficulty,
            "description": p.description,
            "objectives": list(p.objectives or []),
            "required_skills": list(p.required_skills or []),
            "milestones": list(p.milestones or []),
            "estimated_hours": p.estimated_hours,
            "xp_reward": p.xp_reward,
            "submission": {
                "id": str(submissions[p.id].id),
                "status": submissions[p.id].status,
                "description": submissions[p.id].description,
                "repository_url": submissions[p.id].repository_url,
                "demo_url": submissions[p.id].demo_url,
                "feedback": submissions[p.id].feedback,
                "submitted_at": submissions[p.id].submitted_at.isoformat(),
                "completed_at": submissions[p.id].completed_at.isoformat() if submissions[p.id].completed_at else None,
            }
            if p.id in submissions
            else None,
        }
        for p in projects
    ]


@router.post("/projects/{project_id}/submit")
def submit_project(
    project_id: UUID,
    payload: ProjectSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    project = db.execute(
        select(ProjectAssignment).where(ProjectAssignment.id == project_id)
    ).scalar_one_or_none()
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project assignment not found.")

    submission = db.execute(
        select(ProjectSubmission).where(
            ProjectSubmission.user_id == current_user.id,
            ProjectSubmission.project_id == project.id,
        )
    ).scalar_one_or_none()

    now = datetime.now(timezone.utc)
    if submission is None:
        submission = ProjectSubmission(
            user_id=current_user.id,
            project_id=project.id,
            status="completed",
            description=payload.description.strip(),
            repository_url=payload.repository_url,
            demo_url=payload.demo_url,
            feedback=(
                "Submission recorded in NEUROPATH. Note: external repository URLs and live code are "
                "not automatically executed or externally verified in this environment."
            ),
            submitted_at=now,
            completed_at=now,
        )
        db.add(submission)
    else:
        submission.description = payload.description.strip()
        submission.repository_url = payload.repository_url
        submission.demo_url = payload.demo_url
        submission.status = "completed"
        submission.submitted_at = now
        if submission.completed_at is None:
            submission.completed_at = now
        db.add(submission)

    xp_awarded = 0
    if award_xp_once(
        db,
        current_user.id,
        event_key=f"project:{project.id}",
        event_type="project_submitted",
        xp_amount=project.xp_reward,
        description=f"Submitted project: {project.title}",
    ):
        xp_awarded = project.xp_reward

    skill_updates: list[dict[str, Any]] = []
    for sk_name in project.required_skills or []:
        change = upgrade_skill_from_lms(
            db,
            current_user.id,
            skill_name=sk_name,
            target_level=3 if project.difficulty == "beginner" else 4,
            source="project_verified",
        )
        if change:
            skill_updates.append(change)

    unlocked = check_and_award_achievements(db, current_user.id)
    db.commit()
    db.refresh(submission)

    return {
        "id": str(submission.id),
        "project_id": str(project.id),
        "status": submission.status,
        "feedback": submission.feedback,
        "xp_awarded": xp_awarded,
        "skill_updates": skill_updates,
        "new_achievements": unlocked,
        "submitted_at": submission.submitted_at.isoformat(),
    }


# ---------- Weekly Planner ----------
@router.get("/planner")
def get_planner(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    settings_row = db.execute(
        select(LearningPlannerSettings).where(LearningPlannerSettings.user_id == current_user.id)
    ).scalar_one_or_none()
    if settings_row is None:
        settings_row = LearningPlannerSettings(user_id=current_user.id)
        db.add(settings_row)
        db.commit()
        db.refresh(settings_row)

    tasks = (
        db.execute(
            select(LearningTask)
            .where(LearningTask.user_id == current_user.id)
            .order_by(LearningTask.scheduled_date.asc(), LearningTask.created_at.asc())
        )
        .scalars()
        .all()
    )

    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    planned_minutes_this_week = sum(
        t.estimated_minutes for t in tasks if week_start <= t.scheduled_date <= week_end
    )
    completed_minutes_this_week = sum(
        t.estimated_minutes
        for t in tasks
        if week_start <= t.scheduled_date <= week_end and t.status == "completed"
    )

    return {
        "settings": {
            "weekly_hours_target": settings_row.weekly_hours_target,
            "daily_minutes_goal": settings_row.daily_minutes_goal,
            "preferred_days": list(settings_row.preferred_days or []),
        },
        "week_summary": {
            "week_start": week_start.isoformat(),
            "week_end": week_end.isoformat(),
            "planned_minutes": planned_minutes_this_week,
            "completed_minutes": completed_minutes_this_week,
            "target_minutes": settings_row.weekly_hours_target * 60,
        },
        "tasks": [
            {
                "id": str(t.id),
                "title": t.title,
                "description": t.description,
                "task_type": t.task_type,
                "scheduled_date": t.scheduled_date.isoformat(),
                "estimated_minutes": t.estimated_minutes,
                "status": "missed" if (t.status == "pending" and t.scheduled_date < today) else t.status,
                "raw_status": t.status,
                "completed_at": t.completed_at.isoformat() if t.completed_at else None,
            }
            for t in tasks
        ],
    }


@router.patch("/planner/settings")
def update_planner_settings(
    payload: PlannerSettingsUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    row = db.execute(
        select(LearningPlannerSettings).where(LearningPlannerSettings.user_id == current_user.id)
    ).scalar_one_or_none()
    if row is None:
        row = LearningPlannerSettings(user_id=current_user.id)
    row.weekly_hours_target = payload.weekly_hours_target
    row.daily_minutes_goal = payload.daily_minutes_goal
    row.preferred_days = payload.preferred_days
    db.add(row)
    db.commit()
    return {
        "weekly_hours_target": row.weekly_hours_target,
        "daily_minutes_goal": row.daily_minutes_goal,
        "preferred_days": list(row.preferred_days),
    }


@router.post("/planner/tasks", status_code=status.HTTP_201_CREATED)
def create_learning_task(
    payload: LearningTaskCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    task = LearningTask(
        user_id=current_user.id,
        roadmap_id=payload.roadmap_id,
        title=payload.title.strip(),
        description=payload.description.strip() if payload.description else None,
        task_type=payload.task_type,
        scheduled_date=payload.scheduled_date,
        estimated_minutes=payload.estimated_minutes,
        status="pending",
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return {
        "id": str(task.id),
        "title": task.title,
        "description": task.description,
        "task_type": task.task_type,
        "scheduled_date": task.scheduled_date.isoformat(),
        "estimated_minutes": task.estimated_minutes,
        "status": task.status,
    }


@router.patch("/planner/tasks/{task_id}")
def update_learning_task(
    task_id: UUID,
    payload: LearningTaskUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    task = db.execute(
        select(LearningTask).where(
            LearningTask.id == task_id,
            LearningTask.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning task not found.")

    provided = payload.model_fields_set
    if "title" in provided and payload.title:
        task.title = payload.title.strip()
    if "description" in provided:
        task.description = payload.description.strip() if payload.description else None
    if "scheduled_date" in provided and payload.scheduled_date:
        task.scheduled_date = payload.scheduled_date
    if "estimated_minutes" in provided and payload.estimated_minutes:
        task.estimated_minutes = payload.estimated_minutes
    if "status" in provided and payload.status:
        task.status = payload.status
        task.completed_at = datetime.now(timezone.utc) if payload.status == "completed" else None

    db.add(task)
    db.commit()
    db.refresh(task)
    return {
        "id": str(task.id),
        "title": task.title,
        "scheduled_date": task.scheduled_date.isoformat(),
        "estimated_minutes": task.estimated_minutes,
        "status": task.status,
    }


@router.delete("/planner/tasks/{task_id}")
def delete_learning_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    task = db.execute(
        select(LearningTask).where(
            LearningTask.id == task_id,
            LearningTask.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning task not found.")
    db.delete(task)
    db.commit()
    return {"message": "Task deleted."}


# ---------- Analytics ----------
@router.get("/analytics")
def get_learning_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    enrollments = db.execute(
        select(CourseEnrollment).where(CourseEnrollment.user_id == current_user.id)
    ).scalars().all()
    lesson_rows = db.execute(
        select(LessonProgress).where(
            LessonProgress.user_id == current_user.id,
            LessonProgress.is_completed.is_(True),
        )
    ).scalars().all()
    quiz_attempts = db.execute(
        select(QuizAttempt)
        .options(selectinload(QuizAttempt.quiz))
        .where(QuizAttempt.user_id == current_user.id)
        .order_by(QuizAttempt.submitted_at.asc())
    ).scalars().all()
    projects_done = db.execute(
        select(func.count(ProjectSubmission.id)).where(ProjectSubmission.user_id == current_user.id)
    ).scalar_one()
    roadmaps = db.execute(
        select(Roadmap).where(Roadmap.user_id == current_user.id)
    ).scalars().all()
    user_skills = db.execute(
        select(UserSkill).options(selectinload(UserSkill.skill)).where(UserSkill.user_id == current_user.id)
    ).scalars().all()

    # Weekly activity (last 7 UTC days)
    today = datetime.now(timezone.utc).date()
    daily_activity: list[dict[str, Any]] = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        lessons_cnt = sum(1 for r in lesson_rows if r.completed_at and r.completed_at.date() == day)
        quizzes_cnt = sum(1 for r in quiz_attempts if r.submitted_at and r.submitted_at.date() == day)
        daily_activity.append({
            "date": day.isoformat(),
            "label": day.strftime("%a"),
            "lessons": lessons_cnt,
            "quizzes": quizzes_cnt,
            "total": lessons_cnt + quizzes_cnt,
        })

    avg_quiz = (
        round(sum(float(a.score_percent) for a in quiz_attempts) / len(quiz_attempts), 1)
        if quiz_attempts
        else 0.0
    )
    roadmap_avg = (
        round(sum(float(r.progress_percent) for r in roadmaps) / len(roadmaps), 1)
        if roadmaps
        else 0.0
    )

    skills_by_source: dict[str, int] = {}
    for us in user_skills:
        skills_by_source[us.source] = skills_by_source.get(us.source, 0) + 1

    return {
        "overall_course_progress": round(sum(float(e.progress_percent) for e in enrollments) / len(enrollments), 1) if enrollments else 0.0,
        "enrolled_courses": len(enrollments),
        "completed_courses": sum(1 for e in enrollments if e.status == "completed"),
        "completed_lessons": len(lesson_rows),
        "quiz_attempts_count": len(quiz_attempts),
        "average_quiz_score": avg_quiz,
        "projects_completed": projects_done,
        "roadmap_completion_percent": roadmap_avg,
        "streak_days": compute_learning_streak_days(db, current_user.id),
        "total_xp": get_total_xp(db, current_user.id),
        "weekly_activity": daily_activity,
        "skills_by_source": skills_by_source,
        "quiz_history": [
            {
                "quiz_title": a.quiz.title,
                "score_percent": float(a.score_percent),
                "passed": a.passed,
                "submitted_at": a.submitted_at.isoformat(),
            }
            for a in quiz_attempts[-10:]
        ],
        "readiness_snapshot": _compute_readiness_snapshot(current_user, db),
    }


# ---------- Gamification & Achievements ----------
@router.get("/achievements")
def get_achievements_and_leaderboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    definitions = db.execute(select(AchievementDefinition).order_by(AchievementDefinition.xp_bonus.asc())).scalars().all()
    unlocked = {
        ua.achievement_id: ua.awarded_at
        for ua in db.execute(
            select(LearningAchievement).where(LearningAchievement.user_id == current_user.id)
        )
        .scalars()
        .all()
    }
    xp_txs = (
        db.execute(
            select(UserXPTransaction)
            .where(UserXPTransaction.user_id == current_user.id)
            .order_by(UserXPTransaction.created_at.desc())
            .limit(20)
        )
        .scalars()
        .all()
    )

    leaderboard_rows = db.execute(
        select(
            User.id,
            User.full_name,
            func.coalesce(func.sum(UserXPTransaction.xp_amount), 0).label("total_xp"),
        )
        .outerjoin(UserXPTransaction, UserXPTransaction.user_id == User.id)
        .group_by(User.id, User.full_name)
        .order_by(func.coalesce(func.sum(UserXPTransaction.xp_amount), 0).desc(), User.full_name.asc())
        .limit(10)
    ).all()

    return {
        "total_xp": get_total_xp(db, current_user.id),
        "streak_days": compute_learning_streak_days(db, current_user.id),
        "achievements": [
            {
                "id": str(d.id),
                "code": d.code,
                "title": d.title,
                "description": d.description,
                "category": d.category,
                "xp_bonus": d.xp_bonus,
                "unlocked": d.id in unlocked,
                "awarded_at": unlocked[d.id].isoformat() if d.id in unlocked else None,
            }
            for d in definitions
        ],
        "xp_history": [
            {
                "id": str(tx.id),
                "event_type": tx.event_type,
                "xp_amount": tx.xp_amount,
                "description": tx.description,
                "created_at": tx.created_at.isoformat(),
            }
            for tx in xp_txs
        ],
        "leaderboard": [
            {
                "rank": idx,
                "display_name": row.full_name,
                "total_xp": int(row.total_xp or 0),
                "is_current_user": row.id == current_user.id,
            }
            for idx, row in enumerate(leaderboard_rows, start=1)
        ],
    }


# ---------- AI Learning Assistant ----------
@router.post("/assistant/chat")
@limiter.limit(_settings.rate_limit_ai_chat, key_func=get_user_or_ip_key)
async def chat_with_assistant(
    request: Request,
    payload: AssistantChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ = request
    context: dict[str, Any] = {}

    if payload.course_id:
        course = db.execute(select(Course).where(Course.id == payload.course_id)).scalar_one_or_none()
        if course:
            context["course_title"] = course.title
    if payload.lesson_id:
        lesson = db.execute(select(Lesson).where(Lesson.id == payload.lesson_id)).scalar_one_or_none()
        if lesson:
            context["lesson_title"] = lesson.title

    readiness = _compute_readiness_snapshot(current_user, db)
    if readiness:
        context["missing_skills"] = readiness.get("missing_skills", [])

    # Pull recent quiz mistakes
    latest_attempt = db.execute(
        select(QuizAttempt)
        .where(QuizAttempt.user_id == current_user.id)
        .order_by(QuizAttempt.submitted_at.desc())
        .limit(1)
    ).scalar_one_or_none()
    if latest_attempt and latest_attempt.results_breakdown:
        context["last_quiz_mistakes"] = [
            b["prompt"] for b in latest_attempt.results_breakdown if not b.get("is_correct")
        ]

    reply_payload = await generate_assistant_reply(message=payload.message, context=context)
    return {
        "reply": reply_payload["reply"],
        "provider": reply_payload["provider"],
        "fallback_used": reply_payload["fallback_used"],
        "notice": reply_payload["notice"],
        "context_used": {
            "course_title": context.get("course_title"),
            "lesson_title": context.get("lesson_title"),
            "missing_skills_count": len(context.get("missing_skills") or []),
        },
    }
