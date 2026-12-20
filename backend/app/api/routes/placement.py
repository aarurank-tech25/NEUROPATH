from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.deps import get_current_user
from app.core.rate_limit import get_user_or_ip_key, limiter
from app.db.session import get_db
from app.models.placement import (
    AtsAnalysis,
    CompanyProfile,
    InterviewSchedule,
    JobApplication,
    JobListing,
    MockInterviewQuestion,
    MockInterviewSession,
    TechAssessment,
    TechAssessmentAttempt,
)
from app.models.resume import Resume
from app.models.user import User
from app.schemas.placement import (
    ApplicationCreateRequest,
    ApplicationUpdateRequest,
    AtsAnalyzeRequest,
    InterviewScheduleCreateRequest,
    InterviewScheduleUpdateRequest,
    MockInterviewAnswerRequest,
    MockInterviewCreateRequest,
    PlacementCoachRequest,
    TechAssessmentSubmitRequest,
)
from app.services.ai_assistant import generate_assistant_reply
from app.services.placement_engine import (
    analyze_ats_resume_to_jd,
    compute_job_match,
    compute_placement_readiness,
    evaluate_interview_answer,
    generate_interview_questions,
)

router = APIRouter(prefix="/placement", tags=["Placement Ecosystem"])
_settings = get_settings()


# ---------- Readiness Dashboard ----------
@router.get("/dashboard")
def get_placement_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    readiness = compute_placement_readiness(current_user, db)
    applications = (
        db.execute(
            select(JobApplication).where(JobApplication.user_id == current_user.id)
        )
        .scalars()
        .all()
    )
    upcoming_interviews = (
        db.execute(
            select(InterviewSchedule)
            .where(
                InterviewSchedule.user_id == current_user.id,
                InterviewSchedule.status.in_(("scheduled", "rescheduled")),
            )
            .order_by(InterviewSchedule.scheduled_at.asc())
            .limit(5)
        )
        .scalars()
        .all()
    )
    stage_counts: dict[str, int] = {}
    for app in applications:
        stage_counts[app.stage] = stage_counts.get(app.stage, 0) + 1

    return {
        "readiness": readiness,
        "applications_total": len(applications),
        "stage_counts": stage_counts,
        "upcoming_interviews": [
            {
                "id": str(iv.id),
                "company_name": iv.company_name,
                "role_title": iv.role_title,
                "round_name": iv.round_name,
                "scheduled_at": iv.scheduled_at.isoformat(),
                "status": iv.status,
            }
            for iv in upcoming_interviews
        ],
    }


# ---------- Job & Internship Discovery + Explainable Matching ----------
@router.get("/jobs")
def list_jobs(
    q: str = Query(default="", max_length=120),
    location: str = Query(default="", max_length=100),
    listing_type: str = Query(default="", max_length=32),
    role_category: str = Query(default="", max_length=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    stmt = select(JobListing).where(JobListing.is_active.is_(True))
    if q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(JobListing.title.ilike(term) | JobListing.company_name.ilike(term) | JobListing.description.ilike(term))
    if location.strip():
        stmt = stmt.where(JobListing.location.ilike(f"%{location.strip()}%"))
    if listing_type.strip():
        stmt = stmt.where(JobListing.listing_type == listing_type.strip().lower())
    if role_category.strip():
        stmt = stmt.where(JobListing.role_category == role_category.strip())

    jobs = db.execute(stmt.order_by(JobListing.created_at.desc())).scalars().all()
    results = []
    for job in jobs:
        match = compute_job_match(current_user, job, db)
        results.append({
            "id": str(job.id),
            "slug": job.slug,
            "title": job.title,
            "company_name": job.company_name,
            "listing_type": job.listing_type,
            "role_category": job.role_category,
            "location": job.location,
            "work_mode": job.work_mode,
            "experience_level": job.experience_level,
            "min_cgpa": float(job.min_cgpa) if job.min_cgpa is not None else None,
            "salary_min": job.salary_min,
            "salary_max": job.salary_max,
            "currency": job.currency,
            "description": job.description,
            "required_skills": list(job.required_skills or []),
            "preferred_skills": list(job.preferred_skills or []),
            "eligibility": job.eligibility,
            "application_deadline": job.application_deadline.isoformat() if job.application_deadline else None,
            "apply_url": job.apply_url,
            "source_type": job.source_type,
            "source_label": job.source_label,
            "last_verified_at": job.last_verified_at.isoformat() if job.last_verified_at else None,
            "match": match,
        })
    results.sort(key=lambda x: -x["match"]["compatibility_score"])
    return results


# ---------- Company Preparation ----------
@router.get("/companies")
def list_companies(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    _ = current_user
    companies = db.execute(select(CompanyProfile).order_by(CompanyProfile.name.asc())).scalars().all()
    return [
        {
            "id": str(c.id),
            "slug": c.slug,
            "name": c.name,
            "industry": c.industry,
            "description": c.description,
            "source_type": c.source_type,
            "interview_rounds": list(c.interview_rounds or []),
            "technical_topics": list(c.technical_topics or []),
            "hr_questions": list(c.hr_questions or []),
            "assessment_tips": list(c.assessment_tips or []),
            "last_verified_at": c.last_verified_at.isoformat() if c.last_verified_at else None,
        }
        for c in companies
    ]


# ---------- ATS Resume-to-JD Optimizer ----------
@router.get("/ats")
def list_ats_analyses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = (
        db.execute(
            select(AtsAnalysis)
            .options(selectinload(AtsAnalysis.resume))
            .where(AtsAnalysis.user_id == current_user.id)
            .order_by(AtsAnalysis.created_at.desc())
            .limit(15)
        )
        .scalars()
        .all()
    )
    return [
        {
            "id": str(r.id),
            "resume_id": str(r.resume_id),
            "resume_title": r.resume.title if r.resume else "Resume",
            "job_title": r.job_title,
            "compatibility_score": float(r.compatibility_score),
            "keyword_coverage_percent": float(r.keyword_coverage_percent),
            "matched_keywords": list(r.matched_keywords or []),
            "missing_keywords": list(r.missing_keywords or []),
            "suggestions": list(r.suggestions or []),
            "section_checks": dict(r.section_checks or {}),
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/ats/analyze", status_code=status.HTTP_201_CREATED)
def run_ats_analysis(
    payload: AtsAnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    resume = db.execute(
        select(Resume).where(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
    ).scalar_one_or_none()
    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    result = analyze_ats_resume_to_jd(resume, payload.job_title.strip(), payload.job_description.strip())
    record = AtsAnalysis(
        user_id=current_user.id,
        resume_id=resume.id,
        job_title=payload.job_title.strip(),
        job_description=payload.job_description.strip(),
        compatibility_score=Decimal(str(result["compatibility_score"])),
        keyword_coverage_percent=Decimal(str(result["keyword_coverage_percent"])),
        matched_keywords=result["matched_keywords"],
        missing_keywords=result["missing_keywords"],
        suggestions=result["suggestions"],
        section_checks=result["section_checks"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {
        "id": str(record.id),
        "resume_id": str(record.resume_id),
        "resume_title": resume.title,
        "job_title": record.job_title,
        **result,
        "created_at": record.created_at.isoformat(),
    }


# ---------- Application Tracking ----------
@router.get("/applications")
def list_applications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = (
        db.execute(
            select(JobApplication)
            .where(JobApplication.user_id == current_user.id)
            .order_by(JobApplication.updated_at.desc())
        )
        .scalars()
        .all()
    )
    return [
        {
            "id": str(a.id),
            "job_id": str(a.job_id) if a.job_id else None,
            "company_name": a.company_name,
            "role_title": a.role_title,
            "stage": a.stage,
            "applied_date": a.applied_date.isoformat() if a.applied_date else None,
            "follow_up_date": a.follow_up_date.isoformat() if a.follow_up_date else None,
            "notes": a.notes,
            "stage_history": list(a.stage_history or []),
            "updated_at": a.updated_at.isoformat(),
        }
        for a in rows
    ]


@router.post("/applications", status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    app = JobApplication(
        user_id=current_user.id,
        job_id=payload.job_id,
        company_name=payload.company_name.strip(),
        role_title=payload.role_title.strip(),
        stage=payload.stage,
        applied_date=payload.applied_date or (date.today() if payload.stage == "applied" else None),
        follow_up_date=payload.follow_up_date,
        notes=payload.notes.strip() if payload.notes else None,
        stage_history=[{"stage": payload.stage, "at": now_iso}],
    )
    db.add(app)
    db.commit()
    db.refresh(app)
    return {
        "id": str(app.id),
        "company_name": app.company_name,
        "role_title": app.role_title,
        "stage": app.stage,
        "applied_date": app.applied_date.isoformat() if app.applied_date else None,
        "follow_up_date": app.follow_up_date.isoformat() if app.follow_up_date else None,
        "notes": app.notes,
        "stage_history": list(app.stage_history or []),
    }


@router.patch("/applications/{application_id}")
def update_application(
    application_id: UUID,
    payload: ApplicationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    app = db.execute(
        select(JobApplication).where(
            JobApplication.id == application_id,
            JobApplication.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if app is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")

    provided = payload.model_fields_set
    if "stage" in provided and payload.stage and payload.stage != app.stage:
        app.stage = payload.stage
        hist = list(app.stage_history or [])
        hist.append({"stage": payload.stage, "at": datetime.now(timezone.utc).isoformat()})
        app.stage_history = hist
    if "applied_date" in provided:
        app.applied_date = payload.applied_date
    if "follow_up_date" in provided:
        app.follow_up_date = payload.follow_up_date
    if "notes" in provided:
        app.notes = payload.notes.strip() if payload.notes else None

    db.add(app)
    db.commit()
    db.refresh(app)
    return {"id": str(app.id), "stage": app.stage, "stage_history": list(app.stage_history or [])}


@router.delete("/applications/{application_id}")
def delete_application(
    application_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    app = db.execute(
        select(JobApplication).where(
            JobApplication.id == application_id,
            JobApplication.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if app is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    db.delete(app)
    db.commit()
    return {"message": "Application deleted."}


# ---------- Interview Scheduler ----------
@router.get("/interviews/schedule")
def list_scheduled_interviews(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    rows = (
        db.execute(
            select(InterviewSchedule)
            .where(InterviewSchedule.user_id == current_user.id)
            .order_by(InterviewSchedule.scheduled_at.asc())
        )
        .scalars()
        .all()
    )
    return [
        {
            "id": str(iv.id),
            "company_name": iv.company_name,
            "role_title": iv.role_title,
            "round_name": iv.round_name,
            "scheduled_at": iv.scheduled_at.isoformat(),
            "duration_minutes": iv.duration_minutes,
            "status": iv.status,
            "meeting_link": iv.meeting_link,
            "checklist": list(iv.checklist or []),
            "notes": iv.notes,
        }
        for iv in rows
    ]


@router.post("/interviews/schedule", status_code=status.HTTP_201_CREATED)
def schedule_interview(
    payload: InterviewScheduleCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    iv = InterviewSchedule(
        user_id=current_user.id,
        application_id=payload.application_id,
        company_name=payload.company_name.strip(),
        role_title=payload.role_title.strip(),
        round_name=payload.round_name.strip(),
        scheduled_at=payload.scheduled_at,
        duration_minutes=payload.duration_minutes,
        meeting_link=payload.meeting_link,
        notes=payload.notes.strip() if payload.notes else None,
        checklist=[
            {"label": "Review job description & core skills", "done": False},
            {"label": "Rehearse 2–3 project walkthroughs", "done": False},
            {"label": "Prepare 3 questions for the interviewer", "done": False},
        ],
    )
    db.add(iv)
    db.commit()
    db.refresh(iv)
    return {"id": str(iv.id), "status": iv.status, "scheduled_at": iv.scheduled_at.isoformat()}


@router.patch("/interviews/schedule/{schedule_id}")
def update_scheduled_interview(
    schedule_id: UUID,
    payload: InterviewScheduleUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    iv = db.execute(
        select(InterviewSchedule).where(
            InterviewSchedule.id == schedule_id,
            InterviewSchedule.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if iv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scheduled interview not found.")

    provided = payload.model_fields_set
    if "scheduled_at" in provided and payload.scheduled_at:
        iv.scheduled_at = payload.scheduled_at
        if "status" not in provided:
            iv.status = "rescheduled"
    if "status" in provided and payload.status:
        iv.status = payload.status
    if "notes" in provided:
        iv.notes = payload.notes.strip() if payload.notes else None
    if "checklist" in provided and payload.checklist is not None:
        iv.checklist = payload.checklist

    db.add(iv)
    db.commit()
    return {"id": str(iv.id), "status": iv.status}


# ---------- AI Mock Interviews ----------
@router.get("/mock-interviews")
def list_mock_interviews(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    sessions = (
        db.execute(
            select(MockInterviewSession)
            .options(selectinload(MockInterviewSession.questions))
            .where(MockInterviewSession.user_id == current_user.id)
            .order_by(MockInterviewSession.created_at.desc())
        )
        .scalars()
        .all()
    )
    return [
        {
            "id": str(s.id),
            "mode": s.mode,
            "target_role": s.target_role,
            "company_name": s.company_name,
            "duration_minutes": s.duration_minutes,
            "status": s.status,
            "overall_score": float(s.overall_score) if s.overall_score is not None else None,
            "evaluation_summary": s.evaluation_summary,
            "questions": [
                {
                    "id": str(q.id),
                    "question_order": q.question_order,
                    "category": q.category,
                    "prompt": q.prompt,
                    "follow_up_hint": q.follow_up_hint,
                    "answer_text": q.answer_text,
                    "score": float(q.score) if q.score is not None else None,
                    "feedback": q.feedback,
                }
                for q in s.questions
            ],
            "created_at": s.created_at.isoformat(),
        }
        for s in sessions
    ]


@router.post("/mock-interviews", status_code=status.HTTP_201_CREATED)
@limiter.limit(_settings.rate_limit_mock_interview, key_func=get_user_or_ip_key)
def start_mock_interview(
    request: Request,
    payload: MockInterviewCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ = request
    session = MockInterviewSession(
        user_id=current_user.id,
        mode=payload.mode,
        target_role=payload.target_role.strip(),
        company_name=payload.company_name.strip() if payload.company_name else None,
        duration_minutes=payload.duration_minutes,
        status="in_progress",
    )
    db.add(session)
    db.flush()

    q_items = generate_interview_questions(payload.mode, payload.target_role.strip(), payload.company_name)
    for idx, qdata in enumerate(q_items, start=1):
        db.add(
            MockInterviewQuestion(
                session_id=session.id,
                question_order=idx,
                category=qdata["category"],
                prompt=qdata["prompt"],
                follow_up_hint=qdata["follow_up_hint"],
                expected_keywords=qdata["expected_keywords"],
            )
        )

    db.commit()
    loaded = db.execute(
        select(MockInterviewSession)
        .options(selectinload(MockInterviewSession.questions))
        .where(MockInterviewSession.id == session.id)
    ).scalar_one()
    return {
        "id": str(loaded.id),
        "mode": loaded.mode,
        "target_role": loaded.target_role,
        "company_name": loaded.company_name,
        "status": loaded.status,
        "questions": [
            {
                "id": str(q.id),
                "question_order": q.question_order,
                "category": q.category,
                "prompt": q.prompt,
                "follow_up_hint": q.follow_up_hint,
                "answer_text": q.answer_text,
                "score": None,
                "feedback": None,
            }
            for q in loaded.questions
        ],
    }


@router.post("/mock-interviews/{session_id}/answer")
def answer_mock_interview_question(
    session_id: UUID,
    payload: MockInterviewAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    session = db.execute(
        select(MockInterviewSession)
        .options(selectinload(MockInterviewSession.questions))
        .where(
            MockInterviewSession.id == session_id,
            MockInterviewSession.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview session not found.")

    question = next((q for q in session.questions if q.id == payload.question_id), None)
    if question is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found in session.")

    evaluation = evaluate_interview_answer(
        question.prompt,
        payload.answer_text,
        list(question.expected_keywords or []),
    )
    question.answer_text = payload.answer_text.strip()
    question.score = Decimal(str(evaluation["score"]))
    question.feedback = evaluation
    question.answered_at = datetime.now(timezone.utc)
    db.add(question)

    answered = [q for q in session.questions if q.score is not None]
    if answered:
        avg_score = round(sum(float(q.score) for q in answered) / len(answered), 1)
        session.overall_score = Decimal(str(avg_score))
        if len(answered) == len(session.questions):
            session.status = "completed"
            session.completed_at = datetime.now(timezone.utc)
            session.evaluation_summary = {
                "overall_score": avg_score,
                "answered_count": len(answered),
                "total_questions": len(session.questions),
                "note": "Practice evaluation based on transparent rubric criteria.",
            }
        db.add(session)

    db.commit()
    return {
        "question_id": str(question.id),
        "score": evaluation["score"],
        "feedback": evaluation,
        "session_status": session.status,
        "session_overall_score": float(session.overall_score) if session.overall_score is not None else None,
    }


# ---------- Technical Assessments (No untrusted code execution; no answer leaks) ----------
@router.get("/assessments")
def list_tech_assessments(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    items = db.execute(select(TechAssessment).order_by(TechAssessment.title.asc())).scalars().all()
    attempts = (
        db.execute(
            select(TechAssessmentAttempt).where(TechAssessmentAttempt.user_id == current_user.id)
        )
        .scalars()
        .all()
    )
    by_id: dict[UUID, list[TechAssessmentAttempt]] = {}
    for a in attempts:
        by_id.setdefault(a.assessment_id, []).append(a)

    return [
        {
            "id": str(t.id),
            "slug": t.slug,
            "title": t.title,
            "category": t.category,
            "difficulty": t.difficulty,
            "duration_minutes": t.duration_minutes,
            "description": t.description,
            "questions": [
                {
                    "id": q["id"],
                    "type": q["type"],
                    "prompt": q["prompt"],
                    "options": q.get("options", []),
                    "points": q.get("points", 1),
                    # Never expose correct_answer or explanation before submission
                }
                for q in (t.questions or [])
            ],
            "attempt_count": len(by_id.get(t.id, [])),
            "best_score": max((float(a.score_percent) for a in by_id.get(t.id, [])), default=None),
        }
        for t in items
    ]


@router.post("/assessments/{assessment_id}/submit")
def submit_tech_assessment(
    assessment_id: UUID,
    payload: TechAssessmentSubmitRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    assessment = db.execute(
        select(TechAssessment).where(TechAssessment.id == assessment_id)
    ).scalar_one_or_none()
    if assessment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assessment not found.")

    earned = 0
    total = 0
    breakdown: list[dict[str, Any]] = []
    for q in assessment.questions or []:
        qid = q["id"]
        pts = int(q.get("points", 1))
        total += pts
        ans = (payload.answers.get(qid) or "").strip()
        if q["type"] == "coding_manual":
            # Recorded honestly without executing untrusted code
            is_correct = None
            breakdown.append({
                "id": qid,
                "prompt": q["prompt"],
                "submitted": ans,
                "is_correct": None,
                "evaluation_mode": "manual_review",
                "explanation": q.get("explanation", ""),
            })
        else:
            is_correct = ans == str(q.get("correct_answer", ""))
            if is_correct:
                earned += pts
            breakdown.append({
                "id": qid,
                "prompt": q["prompt"],
                "submitted": ans,
                "is_correct": is_correct,
                "correct_answer": q.get("correct_answer"),
                "explanation": q.get("explanation", ""),
            })

    auto_total = sum(int(q.get("points", 1)) for q in (assessment.questions or []) if q["type"] != "coding_manual")
    score_pct = round((earned / auto_total) * 100.0, 2) if auto_total > 0 else 0.0

    attempt = TechAssessmentAttempt(
        user_id=current_user.id,
        assessment_id=assessment.id,
        score_percent=Decimal(str(score_pct)),
        earned_points=earned,
        total_points=auto_total,
        answers=payload.answers,
        breakdown=breakdown,
        submitted_at=datetime.now(timezone.utc),
    )
    db.add(attempt)
    db.commit()
    return {
        "attempt_id": str(attempt.id),
        "score_percent": score_pct,
        "earned_points": earned,
        "total_points": auto_total,
        "breakdown": breakdown,
    }


# ---------- AI Placement Coach ----------
@router.post("/coach/chat")
@limiter.limit(_settings.rate_limit_ai_chat, key_func=get_user_or_ip_key)
async def chat_placement_coach(
    request: Request,
    payload: PlacementCoachRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    _ = request
    readiness = compute_placement_readiness(current_user, db)
    context = {
        "course_title": f"Placement Readiness: {readiness['overall_readiness_score']}% ({readiness['readiness_tier']})",
        "missing_skills": readiness.get("improvement_areas", []),
    }
    res = await generate_assistant_reply(message=payload.message, context=context)
    return {
        "reply": res["reply"],
        "provider": res["provider"],
        "fallback_used": res["fallback_used"],
        "notice": res["notice"],
        "readiness_score": readiness["overall_readiness_score"],
    }
