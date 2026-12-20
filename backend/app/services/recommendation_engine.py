"""Explainable, deterministic weighted Career Recommendation Engine for NEUROPATH.

Weights:
  - Technical Skills Match:  35%
  - Interest Match:          25%
  - Education Compatibility: 15%
  - Career Goal Alignment:   15%
  - Experience Relevance:    10%

Missing user data always scores 0 for that factor — never defaulted to a high/perfect match.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.assessment import CareerAssessment
from app.models.career import Career, CareerSkill
from app.models.experience import Experience
from app.models.profile import Profile
from app.models.resume import Resume
from app.models.skill import UserSkill
from app.models.user import User
from app.services.skill_dictionary import normalize_skill_name

MODEL_VERSION = "neuropath-weighted-v1"

WEIGHTS = {
    "technical_skills": 0.35,
    "interest_match": 0.25,
    "education_compatibility": 0.15,
    "career_goal_alignment": 0.15,
    "experience_relevance": 0.10,
}

# Curated domain metadata used transparently for Interest, Education, and Goal matching
CAREER_METADATA: dict[str, dict[str, Any]] = {
    "backend-engineer": {
        "interest_terms": [
            "backend", "api", "apis", "server", "database", "databases", "distributed",
            "system", "systems", "scalability", "microservices", "software engineering",
            "full-stack", "data systems", "cloud", "performance", "architecture",
        ],
        "soft_strengths": ["analytical reasoning", "systems thinking", "problem solving", "attention to detail"],
        "preferred_departments": ["computer science", "cse", "software", "information technology", "it", "computer engineering", "ece"],
        "preferred_degrees": ["b.tech", "b.e", "m.tech", "b.sc", "m.sc", "bca", "mca", "bachelor", "master"],
        "education_note": "Typically CS, IT, Software Engineering, or equivalent programming foundation.",
        "goal_terms": ["backend", "api", "software engineer", "swe", "server", "distributed", "microservices", "python", "database"],
    },
    "frontend-engineer": {
        "interest_terms": [
            "frontend", "web", "ui", "ux", "design", "interface", "accessibility",
            "product design", "full-stack", "software engineering", "react", "javascript", "responsive",
        ],
        "soft_strengths": ["product intuition", "attention to detail", "user-centered", "communication", "rapid prototyping"],
        "preferred_departments": ["computer science", "cse", "information technology", "it", "design", "hci", "software", "multimedia"],
        "preferred_degrees": ["b.tech", "b.e", "b.sc", "m.sc", "bca", "mca", "b.des", "m.des", "bachelor", "master"],
        "education_note": "CS, IT, Design/HCI, or strong portfolio-backed web engineering background.",
        "goal_terms": ["frontend", "front-end", "ui", "web developer", "react", "software engineer", "full-stack"],
    },
    "full-stack-engineer": {
        "interest_terms": [
            "full-stack", "fullstack", "web", "product", "backend", "frontend",
            "software engineering", "apis", "entrepreneurship", "startup", "application",
        ],
        "soft_strengths": ["rapid prototyping", "problem solving", "adaptability", "systems thinking", "teamwork"],
        "preferred_departments": ["computer science", "cse", "information technology", "it", "software", "computer engineering"],
        "preferred_degrees": ["b.tech", "b.e", "m.tech", "b.sc", "m.sc", "bca", "mca", "bachelor", "master"],
        "education_note": "CS, IT, Software Engineering, or demonstrated end-to-end web development skills.",
        "goal_terms": ["full-stack", "fullstack", "software engineer", "web", "product engineer", "startup", "end-to-end"],
    },
    "data-scientist": {
        "interest_terms": [
            "data science", "data", "analytics", "statistics", "machine learning",
            "applied ai", "ai", "ml", "research", "modeling", "prediction", "experiments",
        ],
        "soft_strengths": ["analytical reasoning", "research & synthesis", "critical thinking", "problem solving"],
        "preferred_departments": ["data science", "statistics", "mathematics", "computer science", "cse", "ai", "machine learning", "analytics", "economics", "physics"],
        "preferred_degrees": ["b.tech", "m.tech", "b.sc", "m.sc", "ph.d", "mca", "master", "bachelor"],
        "education_note": "Data Science, Statistics, Math, CS, or quantitative STEM discipline.",
        "goal_terms": ["data scientist", "data science", "machine learning", "ai", "analytics", "predictive", "research"],
    },
    "data-analyst": {
        "interest_terms": [
            "analytics", "data", "business intelligence", "dashboards", "visualization",
            "reporting", "statistics", "insights", "fintech", "product", "decision",
        ],
        "soft_strengths": ["analytical reasoning", "communication", "attention to detail", "critical thinking", "presentation"],
        "preferred_departments": ["data", "statistics", "mathematics", "economics", "business", "computer science", "cse", "it", "commerce", "analytics"],
        "preferred_degrees": ["b.tech", "b.sc", "m.sc", "bca", "mca", "bba", "mba", "b.com", "bachelor", "master"],
        "education_note": "Open to quantitative, CS, IT, Economics, or Business Analytics backgrounds.",
        "goal_terms": ["data analyst", "analytics", "bi", "business analyst", "dashboard", "sql", "reporting", "insights"],
    },
    "ml-engineer": {
        "interest_terms": [
            "machine learning", "deep learning", "applied ai", "ai", "ml", "nlp",
            "computer vision", "neural", "research", "data systems", "model deployment", "mlops",
        ],
        "soft_strengths": ["research & synthesis", "analytical reasoning", "systems thinking", "problem solving"],
        "preferred_departments": ["computer science", "cse", "artificial intelligence", "ai", "machine learning", "data science", "mathematics", "ece", "electrical"],
        "preferred_degrees": ["b.tech", "m.tech", "b.sc", "m.sc", "ph.d", "master", "bachelor"],
        "education_note": "Strong CS, AI/ML, Data Science, Math, or ECE foundation recommended.",
        "goal_terms": ["ml engineer", "machine learning", "ai engineer", "deep learning", "nlp", "mlops", "llm", "inference"],
    },
    "cloud-devops-engineer": {
        "interest_terms": [
            "cloud", "cloud infrastructure", "devops", "infrastructure", "automation",
            "linux", "containers", "reliability", "sre", "deployment", "ci/cd", "backend",
        ],
        "soft_strengths": ["systems thinking", "problem solving", "attention to detail", "ownership", "adaptability"],
        "preferred_departments": ["computer science", "cse", "information technology", "it", "computer engineering", "ece", "telecommunications", "networks"],
        "preferred_degrees": ["b.tech", "b.e", "m.tech", "b.sc", "bca", "mca", "bachelor", "master"],
        "education_note": "CS, IT, Networking, or Electronics degree paired with Linux/cloud practice.",
        "goal_terms": ["devops", "cloud", "sre", "infrastructure", "kubernetes", "docker", "aws", "platform engineer"],
    },
    "cybersecurity-analyst": {
        "interest_terms": [
            "cybersecurity", "security", "network", "privacy", "risk", "auditing",
            "incident response", "cryptography", "penetration", "cloud", "threat",
        ],
        "soft_strengths": ["attention to detail", "analytical reasoning", "critical thinking", "problem solving"],
        "preferred_departments": ["cybersecurity", "security", "computer science", "cse", "information technology", "it", "networks", "ece"],
        "preferred_degrees": ["b.tech", "b.e", "m.tech", "b.sc", "m.sc", "bca", "mca", "bachelor", "master"],
        "education_note": "Cybersecurity, CS, IT, or Networking foundation; security certs strongly valued.",
        "goal_terms": ["cybersecurity", "security", "soc", "infosec", "pentest", "network security", "analyst"],
    },
    "mobile-developer": {
        "interest_terms": [
            "mobile", "android", "ios", "app", "flutter", "react native",
            "product design", "ui", "ux", "software engineering", "consumer",
        ],
        "soft_strengths": ["product intuition", "attention to detail", "rapid prototyping", "user-centered", "teamwork"],
        "preferred_departments": ["computer science", "cse", "information technology", "it", "software", "computer engineering", "design"],
        "preferred_degrees": ["b.tech", "b.e", "b.sc", "bca", "mca", "bachelor", "master"],
        "education_note": "CS, IT, or Software Engineering with published mobile app projects.",
        "goal_terms": ["mobile", "android", "ios", "flutter", "react native", "app developer"],
    },
    "product-manager": {
        "interest_terms": [
            "product", "product design", "product management", "strategy", "entrepreneurship",
            "user research", "business", "roadmap", "growth", "fintech", "healthtech", "ux",
        ],
        "soft_strengths": ["leadership", "communication", "product intuition", "critical thinking", "project management", "collaboration"],
        "preferred_departments": ["computer science", "cse", "business", "management", "design", "industrial", "economics", "information technology", "it", "engineering"],
        "preferred_degrees": ["b.tech", "b.e", "bba", "mba", "b.des", "b.sc", "m.sc", "bachelor", "master"],
        "education_note": "Flexible across CS, Engineering, Design, Economics, or Business Management.",
        "goal_terms": ["product manager", "pm", "product", "strategy", "roadmap", "founder", "startup", "growth"],
    },
}


@dataclass
class UserSignals:
    skills: dict[str, dict[str, Any]]  # lower_name -> {"name", "category", "proficiency", "source"}
    interests: list[str]
    soft_skills: list[str]
    preferred_domains: list[str]
    primary_areas: list[str]
    target_roles: list[str]
    goal_text: str
    degree: str
    department: str
    education_level: str
    cgpa: float | None
    experiences: list[dict[str, Any]]
    resume_title: str | None
    data_sources_used: list[str]


def _clamp(val: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, val))


def _dedup_strings(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in items:
        s = " ".join(str(raw or "").strip().split())
        if not s:
            continue
        k = s.lower()
        if k not in seen:
            seen.add(k)
            out.append(s)
    return out


def gather_user_signals(
    user: User,
    db: Session,
    *,
    hypothetical_skills: list[dict[str, Any]] | None = None,
) -> UserSignals:
    profile = db.execute(
        select(Profile).where(Profile.user_id == user.id)
    ).scalar_one_or_none()

    user_skills = (
        db.execute(
            select(UserSkill)
            .options(selectinload(UserSkill.skill))
            .where(UserSkill.user_id == user.id)
        )
        .scalars()
        .all()
    )

    experiences = (
        db.execute(
            select(Experience).where(Experience.user_id == user.id)
        )
        .scalars()
        .all()
    )

    assessment = db.execute(
        select(CareerAssessment).where(CareerAssessment.user_id == user.id)
    ).scalar_one_or_none()

    # Use primary analyzed resume, or latest analyzed resume
    resume = db.execute(
        select(Resume)
        .where(Resume.user_id == user.id, Resume.parse_status == "analyzed")
        .order_by(Resume.is_primary.desc(), Resume.analyzed_at.desc().nullslast(), Resume.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    sources_used: list[str] = []
    skill_map: dict[str, dict[str, Any]] = {}

    if user_skills:
        sources_used.append("profile_skills")
    for us in user_skills:
        canonical, category = normalize_skill_name(us.skill.name)
        skill_map[canonical.lower()] = {
            "name": canonical,
            "category": category if category != "Other" else us.skill.category,
            "proficiency": int(us.proficiency_level),
            "source": "profile",
        }

    if resume and resume.confirmed_skills:
        sources_used.append("resume_confirmed_skills")
        for sk in resume.confirmed_skills:
            raw_name = sk.get("name", "")
            if not raw_name:
                continue
            canonical, default_cat = normalize_skill_name(raw_name)
            key = canonical.lower()
            if key not in skill_map:
                skill_map[key] = {
                    "name": canonical,
                    "category": sk.get("category") or default_cat,
                    "proficiency": 3,  # conservative intermediate baseline when unrated in profile
                    "source": "resume",
                }
            elif skill_map[key]["source"] == "profile":
                skill_map[key]["source"] = "profile+resume"

    # Optional hypothetical What-If skills (never saved to DB)
    if hypothetical_skills:
        for h in hypothetical_skills:
            raw_name = str(h.get("name", "")).strip()
            if not raw_name:
                continue
            prof = int(h.get("proficiency_level", 3))
            prof = max(1, min(5, prof))
            canonical, cat = normalize_skill_name(raw_name)
            key = canonical.lower()
            # Hypothetical override takes precedence only inside the simulation
            skill_map[key] = {
                "name": canonical,
                "category": h.get("category") or cat,
                "proficiency": prof,
                "source": "simulated",
            }

    answers = (assessment.answers or {}) if assessment else {}
    if assessment:
        sources_used.append("career_assessment")

    interests = list(profile.interests or []) if profile else []
    soft_skills = list(profile.soft_skills or []) if profile else []
    preferred_domains = list(profile.preferred_domains or []) if profile else []
    target_roles = [profile.target_role] if (profile and profile.target_role) else []
    goal_parts = [profile.career_goals] if (profile and profile.career_goals) else []
    primary_areas: list[str] = []

    if profile:
        if any([profile.degree, profile.department, profile.college, profile.interests, profile.career_goals, profile.target_role]):
            sources_used.append("student_profile")

    if answers:
        st = answers.get("strengths_interests", {})
        tp = answers.get("technical_profile", {})
        cp = answers.get("career_preferences", {})
        gr = answers.get("goals_readiness", {})
        interests.extend(st.get("interests") or [])
        soft_skills.extend(st.get("work_strengths") or [])
        primary_areas.extend(tp.get("primary_areas") or [])
        preferred_domains.extend(cp.get("preferred_domains") or [])
        target_roles.extend(cp.get("target_roles") or [])
        if gr.get("one_year_goal"):
            goal_parts.append(str(gr["one_year_goal"]))
        if gr.get("long_term_vision"):
            goal_parts.append(str(gr["long_term_vision"]))

    parsed_resume = (resume.parsed_data or {}) if resume else {}
    if parsed_resume.get("soft_skills"):
        soft_skills.extend(parsed_resume["soft_skills"])

    degree = (profile.degree or "") if profile else ""
    department = (profile.department or "") if profile else ""
    education_level = (profile.education_level or "") if profile else ""
    cgpa_val: float | None = float(profile.cgpa) if (profile and profile.cgpa is not None) else None

    if not degree and parsed_resume.get("education"):
        degree = str(parsed_resume["education"][0].get("degree") or "")
    if not degree and answers.get("background", {}).get("degree"):
        degree = str(answers["background"]["degree"])
    if not department and answers.get("background", {}).get("department"):
        department = str(answers["background"]["department"])
    if cgpa_val is None and parsed_resume.get("education"):
        raw_cgpa = parsed_resume["education"][0].get("cgpa")
        if raw_cgpa:
            try:
                cgpa_val = float(raw_cgpa)
            except ValueError:
                cgpa_val = None

    exp_entries: list[dict[str, Any]] = []
    if experiences:
        sources_used.append("profile_experiences")
    for e in experiences:
        exp_entries.append({
            "title": f"{e.role_title} at {e.organization}",
            "type": e.entry_type,
            "description": f"{e.description or ''} {' '.join(e.highlights or [])}".strip(),
            "source": "profile",
        })

    if parsed_resume:
        for proj in parsed_resume.get("projects", []):
            exp_entries.append({
                "title": proj.get("title", "Project"),
                "type": "project",
                "description": proj.get("description", ""),
                "source": "resume",
            })
        for r_exp in parsed_resume.get("experience", []):
            exp_entries.append({
                "title": r_exp.get("title", "Experience"),
                "type": "experience",
                "description": r_exp.get("description", ""),
                "source": "resume",
            })

    return UserSignals(
        skills=skill_map,
        interests=_dedup_strings(interests),
        soft_skills=_dedup_strings(soft_skills),
        preferred_domains=_dedup_strings(preferred_domains),
        primary_areas=_dedup_strings(primary_areas),
        target_roles=_dedup_strings(target_roles),
        goal_text=" ".join(p for p in goal_parts if p).strip(),
        degree=degree.strip(),
        department=department.strip(),
        education_level=education_level.strip(),
        cgpa=cgpa_val,
        experiences=exp_entries,
        resume_title=resume.title if resume else None,
        data_sources_used=sorted(set(sources_used)),
    )


def _score_technical_skills(
    career: Career,
    signals: UserSignals,
) -> tuple[float, list[dict[str, Any]], list[dict[str, Any]], str]:
    reqs = list(career.career_skills)
    if not reqs:
        return 0.0, [], [], "No skill requirements configured for this career."

    matching: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []
    total_weight = 0.0
    earned_weight = 0.0

    for req in reqs:
        s_name = req.skill.name
        w = float(req.importance_weight)
        req_lvl = int(req.required_level)
        total_weight += w
        user_entry = signals.skills.get(s_name.lower())

        if user_entry is not None:
            user_lvl = int(user_entry["proficiency"])
            ratio = min(1.0, user_lvl / max(req_lvl, 1))
            earned_weight += w * ratio
            matching.append({
                "name": s_name,
                "category": req.skill.category,
                "is_core": req.is_core,
                "required_level": req_lvl,
                "user_level": user_lvl,
                "source": user_entry["source"],
                "importance_weight": w,
                "met_required_level": user_lvl >= req_lvl,
            })
        else:
            missing.append({
                "name": s_name,
                "category": req.skill.category,
                "is_core": req.is_core,
                "required_level": req_lvl,
                "user_level": 0,
                "importance_weight": w,
                "gap_levels": req_lvl,
            })

    matching.sort(key=lambda s: (not s["is_core"], -s["importance_weight"], s["name"]))
    missing.sort(key=lambda s: (not s["is_core"], -s["importance_weight"], s["name"]))

    score = _clamp((earned_weight / total_weight) * 100.0) if total_weight > 0 else 0.0
    if not signals.skills:
        note = "No technical skills recorded in profile or confirmed resume yet."
    else:
        fully_met = sum(1 for s in matching if s["met_required_level"])
        note = (
            f"Matched {len(matching)}/{len(reqs)} required skills "
            f"({fully_met} at or above required proficiency)."
        )
    return round(score, 1), matching, missing, note


def _score_interests(career: Career, meta: dict[str, Any], signals: UserSignals) -> tuple[float, str]:
    user_blob_terms = signals.interests + signals.preferred_domains + signals.primary_areas + signals.soft_skills
    if not user_blob_terms:
        return 0.0, "No interests, strengths, or preferred domains recorded yet."

    blob = " ".join(user_blob_terms).lower()
    interest_terms: list[str] = meta.get("interest_terms", [])
    soft_terms: list[str] = meta.get("soft_strengths", [])

    int_hits = [t for t in interest_terms if t in blob]
    soft_hits = [t for t in soft_terms if t in blob]

    # Interest & technical focus area alignment (up to 75 pts of factor), soft strengths (up to 25 pts)
    int_score = min(75.0, len(set(int_hits)) * 22.0)
    soft_score = min(25.0, len(set(soft_hits)) * 10.0)
    domain_bonus = 15.0 if career.domain.lower() in blob else 0.0

    total = _clamp(int_score + soft_score + domain_bonus)
    if int_hits or soft_hits:
        matched_preview = ", ".join(sorted(set(int_hits + soft_hits))[:4])
        note = f"Aligned with your recorded interests/strengths: {matched_preview}."
    else:
        note = "Limited direct overlap with your currently listed interests and strengths."
    return round(total, 1), note


def _score_education(career: Career, meta: dict[str, Any], signals: UserSignals) -> tuple[float, str]:
    _ = career
    if not signals.degree and not signals.department and not signals.education_level:
        return 0.0, "No education details recorded yet."

    deg_lower = f"{signals.degree} {signals.education_level}".lower()
    dept_lower = signals.department.lower()

    deg_match = any(d in deg_lower for d in meta.get("preferred_degrees", []))
    dept_match = any(d in dept_lower for d in meta.get("preferred_departments", []))

    pts = 0.0
    if signals.degree or signals.education_level:
        pts += 40.0 if deg_match else 22.0
    if signals.department:
        pts += 45.0 if dept_match else 18.0
    if signals.cgpa is not None:
        if signals.cgpa >= 8.0:
            pts += 15.0
        elif signals.cgpa >= 7.0:
            pts += 11.0
        elif signals.cgpa >= 6.0:
            pts += 7.0
        else:
            pts += 4.0

    total = _clamp(pts)
    if dept_match:
        note = f"{signals.department or signals.degree} aligns well with this career path."
    elif signals.department:
        note = f"{signals.department} is transferable; domain-specific coursework or projects can bridge the gap."
    else:
        note = "Degree recorded; add your department/major for more accurate compatibility."
    return round(total, 1), note


def _score_goals(career: Career, meta: dict[str, Any], signals: UserSignals) -> tuple[float, str]:
    if not signals.target_roles and not signals.goal_text and not signals.preferred_domains:
        return 0.0, "No career goals, target role, or preferred domains recorded yet."

    blob = " ".join(signals.target_roles + signals.preferred_domains + [signals.goal_text]).lower()
    title_tokens = [tok for tok in career.title.lower().split() if len(tok) > 2]
    goal_terms: list[str] = meta.get("goal_terms", [])

    role_direct = any(
        career.title.lower() in r.lower() or r.lower() in career.title.lower()
        for r in signals.target_roles
    )
    term_hits = [t for t in goal_terms if t in blob]
    title_hits = [t for t in title_tokens if t in blob]
    domain_hit = career.domain.lower() in " ".join(signals.preferred_domains).lower()

    pts = 0.0
    if role_direct:
        pts += 60.0
    else:
        pts += min(35.0, len(set(title_hits)) * 20.0)
    if domain_hit:
        pts += 25.0
    pts += min(30.0, len(set(term_hits)) * 12.0)

    total = _clamp(pts)
    if role_direct:
        note = f"Directly matches your target role ({career.title})."
    elif domain_hit or term_hits:
        note = "Aligned with your stated career goals and preferred domain."
    else:
        note = "Weak overlap with your currently stated target role and goals."
    return round(total, 1), note


def _score_experience(
    career: Career,
    signals: UserSignals,
) -> tuple[float, list[dict[str, Any]], str]:
    if not signals.experiences:
        return 0.0, [], "No internships, work experience, or projects recorded yet."

    req_names = [req.skill.name for req in career.career_skills]
    relevant: list[dict[str, Any]] = []

    for exp in signals.experiences:
        blob = f"{exp['title']} {exp['description']}".lower()
        matched_skills = [n for n in req_names if n.lower() in blob]
        if matched_skills or any(w in blob for w in career.title.lower().split() if len(w) > 3):
            relevant.append({
                "title": exp["title"],
                "type": exp["type"],
                "source": exp["source"],
                "matched_skills": sorted(set(matched_skills)),
            })

    # Score based on relevant experience count + breadth of skills demonstrated
    skill_union = {s for r in relevant for s in r["matched_skills"]}
    pts = min(60.0, len(relevant) * 28.0) + min(40.0, len(skill_union) * 10.0)
    total = _clamp(pts)

    if relevant:
        note = f"{len(relevant)} relevant project/experience record(s) demonstrate skills for this role."
    else:
        note = "Experience recorded, though none explicitly reference this career's core skills."
    return round(total, 1), relevant[:6], note


def _estimate_learning_effort(missing_skills: list[dict[str, Any]]) -> tuple[int, str]:
    hours = 0
    for s in missing_skills:
        base = 24 if s["is_core"] else 14
        hours += base + max(0, s["required_level"] - 2) * 8
    if hours <= 40:
        label = "Low"
    elif hours <= 110:
        label = "Moderate"
    elif hours <= 190:
        label = "High"
    else:
        label = "Substantial"
    return hours, label


def _readiness_category(score: float, core_missing_count: int) -> str:
    if score >= 75 and core_missing_count <= 1:
        return "Ready to Apply"
    if score >= 55:
        return "Strong Candidate"
    if score >= 35:
        return "Developing Fit"
    return "Early Exploration"


def evaluate_all_careers(
    user: User,
    db: Session,
    *,
    hypothetical_skills: list[dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], UserSignals]:
    signals = gather_user_signals(user, db, hypothetical_skills=hypothetical_skills)
    careers = (
        db.execute(
            select(Career)
            .options(selectinload(Career.career_skills).selectinload(CareerSkill.skill))
            .order_by(Career.title.asc())
        )
        .scalars()
        .all()
    )

    evaluated: list[dict[str, Any]] = []
    for career in careers:
        meta = CAREER_METADATA.get(
            career.slug,
            {
                "interest_terms": [career.domain.lower(), *career.title.lower().split()],
                "soft_strengths": [],
                "preferred_departments": [],
                "preferred_degrees": [],
                "education_note": "Relevant academic or portfolio-based foundation.",
                "goal_terms": [career.title.lower(), career.domain.lower()],
            },
        )

        s_skill, matching, missing, skill_note = _score_technical_skills(career, signals)
        s_int, int_note = _score_interests(career, meta, signals)
        s_edu, edu_note = _score_education(career, meta, signals)
        s_goal, goal_note = _score_goals(career, meta, signals)
        s_exp, relevant_projects, exp_note = _score_experience(career, signals)

        weighted = {
            "technical_skills": {
                "label": "Technical Skills Match",
                "weight_percent": 35,
                "score": s_skill,
                "contribution": round(s_skill * WEIGHTS["technical_skills"], 2),
                "note": skill_note,
            },
            "interest_match": {
                "label": "Interest Match",
                "weight_percent": 25,
                "score": s_int,
                "contribution": round(s_int * WEIGHTS["interest_match"], 2),
                "note": int_note,
            },
            "education_compatibility": {
                "label": "Education Compatibility",
                "weight_percent": 15,
                "score": s_edu,
                "contribution": round(s_edu * WEIGHTS["education_compatibility"], 2),
                "note": edu_note,
            },
            "career_goal_alignment": {
                "label": "Career Goal Alignment",
                "weight_percent": 15,
                "score": s_goal,
                "contribution": round(s_goal * WEIGHTS["career_goal_alignment"], 2),
                "note": goal_note,
            },
            "experience_relevance": {
                "label": "Experience Relevance",
                "weight_percent": 10,
                "score": s_exp,
                "contribution": round(s_exp * WEIGHTS["experience_relevance"], 2),
                "note": exp_note,
            },
        }

        final_score = round(
            _clamp(sum(v["contribution"] for v in weighted.values())),
            1,
        )

        core_missing = [m for m in missing if m["is_core"]]
        est_hours, effort_label = _estimate_learning_effort(missing)
        readiness = _readiness_category(final_score, len(core_missing))

        # Construct evidence-based rationale ("why this career matches")
        top_factors = sorted(
            weighted.values(),
            key=lambda x: x["contribution"],
            reverse=True,
        )
        why_reasons = [f["note"] for f in top_factors if f["score"] >= 30][:3]
        if not why_reasons:
            why_reasons = ["Complete more profile sections, skills, and assessment steps to unlock stronger personalized rationale."]

        next_steps: list[str] = []
        if core_missing:
            core_names = ", ".join(s["name"] for s in core_missing[:3])
            next_steps.append(f"Build practical depth in missing core skills: {core_names}.")
        below_level = [m for m in matching if not m["met_required_level"] and m["is_core"]]
        if below_level:
            names = ", ".join(f"{m['name']} (to L{m['required_level']})" for m in below_level[:2])
            next_steps.append(f"Raise proficiency on core skills: {names}.")
        if not relevant_projects:
            next_steps.append(f"Create a targeted portfolio project demonstrating {career.title} fundamentals.")
        if not next_steps:
            next_steps.append(f"Refine resume metrics and prepare interviews targeting {career.title} roles.")

        evaluated.append({
            "career_id": str(career.id),
            "career_slug": career.slug,
            "career_title": career.title,
            "domain": career.domain,
            "experience_level": career.experience_level,
            "growth_outlook": career.growth_outlook,
            "description": career.description,
            "match_score": final_score,
            "readiness_level": readiness,
            "rationale": " ".join(why_reasons),
            "why_matches": why_reasons,
            "factor_breakdown": weighted,
            "matching_skills": matching,
            "missing_skills": missing,
            "relevant_projects": relevant_projects,
            "suggested_next_steps": next_steps,
            "estimated_learning_hours": est_hours,
            "learning_effort": effort_label,
            "education_requirement": meta["education_note"],
            "required_proficiency_avg": round(
                sum(r.required_level for r in career.career_skills) / max(len(career.career_skills), 1),
                1,
            ),
        })

    evaluated.sort(key=lambda c: (-c["match_score"], len(c["missing_skills"]), c["career_title"]))
    return evaluated, signals
