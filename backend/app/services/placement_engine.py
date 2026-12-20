"""Explainable Phase 6 Engines: Job Matching, ATS Optimizer, Mock Interview Evaluator, Placement Readiness."""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.lms import CourseEnrollment, ProjectSubmission, QuizAttempt
from app.models.placement import (
    JobApplication,
    JobListing,
    MockInterviewSession,
    TechAssessmentAttempt,
)
from app.models.resume import Resume
from app.models.user import User
from app.services.recommendation_engine import gather_user_signals
from app.services.skill_dictionary import identify_technical_skills

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "will", "have", "your",
    "are", "you", "our", "not", "but", "can", "all", "into", "about", "more",
    "experience", "role", "team", "work", "skills", "using", "strong", "ability",
}


def compute_job_match(user: User, job: JobListing, db: Session) -> dict[str, Any]:
    signals = gather_user_signals(user, db)
    user_skills = set(signals.skills.keys())

    req_skills = list(job.required_skills or [])
    pref_skills = list(job.preferred_skills or [])

    matched_req = [s for s in req_skills if s.lower() in user_skills]
    missing_req = [s for s in req_skills if s.lower() not in user_skills]
    matched_pref = [s for s in pref_skills if s.lower() in user_skills]
    missing_pref = [s for s in pref_skills if s.lower() not in user_skills]

    req_ratio = (len(matched_req) / len(req_skills)) if req_skills else 0.0
    pref_ratio = (len(matched_pref) / len(pref_skills)) if pref_skills else 0.0
    skill_score = round((req_ratio * 0.8 + pref_ratio * 0.2) * 100.0, 1)

    edu_score = 0.0
    if signals.degree or signals.department:
        edu_score = 70.0
        if job.min_cgpa is None:
            edu_score = 90.0
        elif signals.cgpa is not None:
            edu_score = 100.0 if signals.cgpa >= float(job.min_cgpa) else 55.0

    exp_score = min(100.0, len(signals.experiences) * 35.0) if signals.experiences else 0.0

    # Overall weighted compatibility: 65% skills, 20% education, 15% experience
    overall = round((skill_score * 0.65) + (edu_score * 0.20) + (exp_score * 0.15), 1)

    actions: list[str] = []
    if missing_req:
        actions.append(f"Address missing required skill(s): {', '.join(missing_req[:4])}.")
    if missing_pref:
        actions.append(f"Optional advantage skills to add: {', '.join(missing_pref[:3])}.")
    if not signals.experiences:
        actions.append("Add internships or portfolio projects to strengthen experience fit.")
    if not actions:
        actions.append("Strong match — tailor your resume summary and consider applying.")

    return {
        "compatibility_score": overall,
        "skill_score": skill_score,
        "education_score": round(edu_score, 1),
        "experience_score": round(exp_score, 1),
        "matching_skills": matched_req + matched_pref,
        "missing_skills": missing_req,
        "missing_preferred_skills": missing_pref,
        "suggested_actions": actions,
    }


def analyze_ats_resume_to_jd(resume: Resume, job_title: str, job_description: str) -> dict[str, Any]:
    resume_text = resume.raw_text or ""
    resume_lower = resume_text.lower()
    jd_skills = [s["name"] for s in identify_technical_skills(job_description)]
    resume_skills = {s.get("name", "").lower() for s in (resume.confirmed_skills or [])}

    # Also extract salient JD keywords not in skill dictionary
    jd_words = {
        w.lower()
        for w in re.findall(r"\b[A-Za-z][A-Za-z0-9+#\.]{2,}\b", job_description)
        if w.lower() not in STOPWORDS
    }
    target_keywords = sorted(set(jd_skills)) if jd_skills else sorted(list(jd_words))[:20]

    matched: list[str] = []
    missing: list[str] = []
    for kw in target_keywords:
        if kw.lower() in resume_skills or re.search(rf"(?<![A-Za-z0-9]){re.escape(kw.lower())}(?![A-Za-z0-9])", resume_lower):
            matched.append(kw)
        else:
            missing.append(kw)

    kw_pct = round((len(matched) / len(target_keywords)) * 100.0, 1) if target_keywords else 0.0
    parsed = dict(resume.parsed_data or {})
    contact = parsed.get("contact", {})
    section_checks = {
        "has_contact_email": bool(contact.get("email")),
        "has_education": len(parsed.get("education", [])) > 0,
        "has_projects": len(parsed.get("projects", [])) > 0,
        "has_experience": len(parsed.get("experience", [])) > 0,
        "has_skills_section": len(resume.confirmed_skills or []) > 0,
    }
    completeness_pct = round((sum(1 for v in section_checks.values() if v) / len(section_checks)) * 100.0, 1)
    compatibility = round((kw_pct * 0.70) + (completeness_pct * 0.30), 1)

    suggestions: list[dict[str, str]] = []
    if missing:
        suggestions.append({
            "priority": "high",
            "area": "Keyword Coverage",
            "message": f"If genuinely part of your background, explicitly include: {', '.join(missing[:6])}. Never fabricate unlearned skills.",
        })
    if not section_checks["has_projects"]:
        suggestions.append({
            "priority": "medium",
            "area": "Projects",
            "message": f"Add 1–2 relevant projects demonstrating fit for {job_title}.",
        })
    if not section_checks["has_experience"]:
        suggestions.append({
            "priority": "medium",
            "area": "Experience",
            "message": "Highlight internships, research, or collaborative engineering contributions.",
        })
    if not contact.get("linkedin_url") and not contact.get("github_url"):
        suggestions.append({
            "priority": "low",
            "area": "Formatting",
            "message": "Add LinkedIn and GitHub URLs to your header for recruiter context.",
        })

    return {
        "compatibility_score": compatibility,
        "keyword_coverage_percent": kw_pct,
        "matched_keywords": matched,
        "missing_keywords": missing,
        "section_checks": section_checks,
        "suggestions": suggestions,
    }


def generate_interview_questions(mode: str, target_role: str, company_name: str | None) -> list[dict[str, Any]]:
    company_ctx = f" at {company_name}" if company_name else ""
    bank: dict[str, list[dict[str, Any]]] = {
        "hr": [
            {
                "category": "Introduction",
                "prompt": f"Walk me through your background and why you are interested in the {target_role} role{company_ctx}.",
                "follow_up_hint": "Connect one concrete project or internship directly to the role.",
                "expected_keywords": ["project", "experience", "role", "learn", "goal", "team"],
            },
            {
                "category": "Collaboration",
                "prompt": "Tell me about a time you navigated a disagreement or blocker on a team project.",
                "follow_up_hint": "Use the STAR method: Situation, Task, Action, Result.",
                "expected_keywords": ["team", "situation", "action", "result", "resolved", "communication"],
            },
            {
                "category": "Growth",
                "prompt": "What is one technical or professional skill you are actively improving right now, and how?",
                "follow_up_hint": "Mention concrete practice, courses, or projects rather than vague claims.",
                "expected_keywords": ["improving", "practice", "project", "course", "feedback", "build"],
            },
        ],
        "behavioral": [
            {
                "category": "Ownership",
                "prompt": "Describe a time you took ownership of a problem outside your initial assignment.",
                "follow_up_hint": "Highlight measurable impact and what you learned.",
                "expected_keywords": ["ownership", "problem", "action", "result", "impact", "learned"],
            },
            {
                "category": "Prioritization",
                "prompt": "How do you prioritize tasks when facing multiple tight deadlines?",
                "follow_up_hint": "Mention trade-offs, communication, and breaking work into milestones.",
                "expected_keywords": ["priority", "deadline", "milestone", "communicate", "impact", "plan"],
            },
            {
                "category": "Resilience",
                "prompt": "Share a mistake or failed approach in a project and how you recovered.",
                "follow_up_hint": "Explain the root cause and the safeguard you added afterward.",
                "expected_keywords": ["mistake", "root cause", "fixed", "test", "learned", "improved"],
            },
        ],
        "technical": [
            {
                "category": "Architecture",
                "prompt": f"Explain the architecture of a project you built relevant to {target_role}, including one key technical trade-off.",
                "follow_up_hint": "Mention data flow, storage, APIs, testing, or scalability.",
                "expected_keywords": ["api", "database", "architecture", "trade-off", "performance", "test"],
            },
            {
                "category": "Debugging",
                "prompt": "Walk through how you diagnose a slow or failing endpoint in a production-style web application.",
                "follow_up_hint": "Cover logs, reproduction, database query plans, and verification.",
                "expected_keywords": ["logs", "reproduce", "query", "index", "latency", "test"],
            },
            {
                "category": "Security & Quality",
                "prompt": "What are the most important security and validation practices when exposing user-specific APIs?",
                "follow_up_hint": "Include authentication, authorization/isolation, input validation, and password hashing.",
                "expected_keywords": ["auth", "jwt", "validation", "hash", "isolation", "permission"],
            },
        ],
    }
    if mode in ("company", "role"):
        return bank["technical"][:2] + bank["hr"][:1]
    return bank.get(mode, bank["technical"])


def evaluate_interview_answer(prompt: str, answer_text: str, expected_keywords: list[str]) -> dict[str, Any]:
    _ = prompt
    words = answer_text.strip().split()
    word_count = len(words)
    lower = answer_text.lower()

    matched_kw = [kw for kw in expected_keywords if kw.lower() in lower]
    kw_ratio = (len(matched_kw) / len(expected_keywords)) if expected_keywords else 0.5

    # Transparent rule-based rubric (not claimed as objective truth)
    clarity = min(100.0, 40.0 + (word_count / 60.0) * 60.0) if word_count > 0 else 0.0
    relevance = round(min(100.0, kw_ratio * 100.0), 1)
    structure_hits = sum(
        1 for marker in ("first", "second", "then", "because", "result", "learned", "specifically", "for example")
        if marker in lower
    )
    structure = round(min(100.0, 35.0 + structure_hits * 22.0), 1) if word_count > 0 else 0.0

    score = round((relevance * 0.45) + (clarity * 0.30) + (structure * 0.25), 1)

    strengths: list[str] = []
    weaknesses: list[str] = []
    if word_count >= 35:
        strengths.append("Provided sufficient detail to convey your thought process.")
    else:
        weaknesses.append("Answer is concise; expand with concrete context, actions, and measurable outcomes.")
    if matched_kw:
        strengths.append(f"Addressed relevant concepts: {', '.join(matched_kw[:4])}.")
    else:
        weaknesses.append("Include more role-specific concepts and technical vocabulary.")
    if structure_hits >= 1:
        strengths.append("Used clear logical transitions to structure your response.")
    else:
        weaknesses.append("Organize the response using Situation → Action → Result or numbered points.")

    return {
        "score": score,
        "criteria": {
            "relevance": relevance,
            "clarity": round(clarity, 1),
            "structure": structure,
        },
        "strengths": strengths,
        "weaknesses": weaknesses,
        "suggested_improvement": (
            f"Consider weaving in concepts like: {', '.join(k for k in expected_keywords if k not in matched_kw)[:120]}."
            if len(matched_kw) < len(expected_keywords)
            else "Strong coverage of expected themes. Quantify the outcome to make the answer even sharper."
        ),
        "note": "Evaluated with transparent heuristic criteria (relevance 45%, clarity 30%, structure 25%). Treat as practice guidance.",
    }


def compute_placement_readiness(user: User, db: Session) -> dict[str, Any]:
    """Explainable weighted Placement Readiness score (missing data scores 0, never guaranteed placement)."""
    resume = db.execute(
        select(Resume)
        .where(Resume.user_id == user.id, Resume.parse_status == "analyzed")
        .order_by(Resume.is_primary.desc(), Resume.quality_score.desc().nullslast())
        .limit(1)
    ).scalar_one_or_none()
    resume_score = float(resume.quality_score) if (resume and resume.quality_score is not None) else 0.0

    signals = gather_user_signals(user, db)
    verified_skills_count = sum(
        1 for s in signals.skills.values() if s.get("source") in ("profile+resume", "profile") or s.get("proficiency", 0) >= 3
    )
    skill_score = min(100.0, verified_skills_count * 10.0)

    completed_courses = db.execute(
        select(func.count(CourseEnrollment.id)).where(
            CourseEnrollment.user_id == user.id, CourseEnrollment.status == "completed"
        )
    ).scalar_one()
    passed_quizzes = db.execute(
        select(func.count(QuizAttempt.id)).where(
            QuizAttempt.user_id == user.id, QuizAttempt.passed.is_(True)
        )
    ).scalar_one()
    lms_score = min(100.0, completed_courses * 35.0 + passed_quizzes * 30.0)

    tech_attempts = db.execute(
        select(TechAssessmentAttempt).where(TechAssessmentAttempt.user_id == user.id)
    ).scalars().all()
    tech_score = max((float(a.score_percent) for a in tech_attempts), default=0.0)

    interviews = db.execute(
        select(MockInterviewSession).where(
            MockInterviewSession.user_id == user.id,
            MockInterviewSession.status == "completed",
            MockInterviewSession.overall_score.isnot(None),
        )
    ).scalars().all()
    interview_score = max((float(i.overall_score) for i in interviews), default=0.0)

    projects_done = db.execute(
        select(func.count(ProjectSubmission.id)).where(ProjectSubmission.user_id == user.id)
    ).scalar_one()
    project_score = min(100.0, projects_done * 50.0)

    applications = db.execute(
        select(func.count(JobApplication.id)).where(JobApplication.user_id == user.id)
    ).scalar_one()
    app_score = min(100.0, applications * 25.0)

    factors = {
        "resume_quality": {"label": "Resume Quality", "weight": 20, "score": round(resume_score, 1)},
        "verified_skills": {"label": "Technical Skills Breadth", "weight": 20, "score": round(skill_score, 1)},
        "learning_achievements": {"label": "LMS Courses & Quizzes", "weight": 15, "score": round(lms_score, 1)},
        "technical_assessments": {"label": "Technical Assessments", "weight": 15, "score": round(tech_score, 1)},
        "mock_interviews": {"label": "Mock Interview Practice", "weight": 15, "score": round(interview_score, 1)},
        "project_evidence": {"label": "Project Submissions", "weight": 10, "score": round(project_score, 1)},
        "application_activity": {"label": "Application Readiness", "weight": 5, "score": round(app_score, 1)},
    }

    overall = round(
        sum((f["score"] * f["weight"]) / 100.0 for f in factors.values()),
        1,
    )

    strengths = [f["label"] for f in factors.values() if f["score"] >= 70]
    improvements = [f["label"] for f in factors.values() if f["score"] < 50]

    tier = (
        "Placement Ready" if overall >= 75
        else "Well Prepared" if overall >= 55
        else "Building Readiness" if overall >= 30
        else "Early Stage"
    )

    return {
        "overall_readiness_score": overall,
        "readiness_tier": tier,
        "factors": factors,
        "strengths": strengths,
        "improvement_areas": improvements,
        "disclaimer": (
            "This score is a transparent estimate based on your recorded NEUROPATH activity and does not guarantee job placement."
        ),
    }
