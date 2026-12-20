"""Transparent rule-based Resume Quality Analysis (no randomness, no fake ATS claims)."""

from __future__ import annotations

import re
from typing import Any

ACTION_VERBS = {
    "built", "developed", "designed", "implemented", "created", "engineered",
    "optimized", "improved", "reduced", "increased", "automated", "deployed",
    "led", "managed", "analyzed", "architected", "launched", "migrated",
    "integrated", "collaborated", "authored", "refactored", "scaled", "streamlined",
}
METRIC_RE = re.compile(r"(?:\b\d+(?:\.\d+)?%|\b\d+x\b|\$\s?\d+|\b\d+\s?(?:users|ms|seconds|hours|requests|records|clients|projects))", re.IGNORECASE)


def _count_action_verbs(entries: list[dict[str, Any]]) -> int:
    text = " ".join(f"{e.get('title', '')} {e.get('description', '')}" for e in entries).lower()
    return sum(1 for verb in ACTION_VERBS if re.search(rf"\b{verb}\b", text))


def _count_metrics(entries: list[dict[str, Any]]) -> int:
    text = " ".join(f"{e.get('title', '')} {e.get('description', '')}" for e in entries)
    return len(METRIC_RE.findall(text))


def _tier_from_score(score: float) -> str:
    if score >= 85:
        return "Strong"
    if score >= 70:
        return "Good"
    if score >= 50:
        return "Developing"
    return "Needs Work"


def analyze_resume_quality(
    parsed_data: dict[str, Any],
    confirmed_skills: list[dict[str, str]],
    raw_text: str,
    layout_metrics: dict[str, Any],
) -> dict[str, Any]:
    """Compute a transparent weighted 0–100 Resume Quality Score across 6 dimensions."""
    contact = parsed_data.get("contact", {})
    education = parsed_data.get("education", [])
    projects = parsed_data.get("projects", [])
    internships = parsed_data.get("internships", [])
    experience = parsed_data.get("experience", [])
    certifications = parsed_data.get("certifications", [])
    soft_skills = parsed_data.get("soft_skills", [])

    recommendations: list[dict[str, str]] = []
    missing_sections: list[str] = []

    # 1. Resume Completeness (25 pts)
    completeness_checks = [
        ("Full name", bool(parsed_data.get("name")), 4),
        ("Email address", bool(contact.get("email")), 5),
        ("Phone number", bool(contact.get("phone")), 3),
        ("LinkedIn or GitHub link", bool(contact.get("linkedin_url") or contact.get("github_url")), 4),
        ("Education section", len(education) > 0, 5),
        ("Projects or Experience", len(projects) > 0 or len(experience) > 0 or len(internships) > 0, 4),
    ]
    completeness_score = sum(pts for _, ok, pts in completeness_checks if ok)
    if not contact.get("email"):
        missing_sections.append("Contact Email")
        recommendations.append({
            "priority": "high",
            "area": "Completeness",
            "message": "Add a clearly formatted email address at the top of your resume.",
        })
    if not (contact.get("linkedin_url") or contact.get("github_url")):
        missing_sections.append("LinkedIn / GitHub Profile")
        recommendations.append({
            "priority": "medium",
            "area": "Completeness",
            "message": "Include LinkedIn and/or GitHub URLs so reviewers can inspect your work.",
        })
    if not parsed_data.get("summary"):
        missing_sections.append("Professional Summary")
        recommendations.append({
            "priority": "low",
            "area": "Completeness",
            "message": "Consider adding a concise 2–3 line summary aligned with your target role.",
        })
    if not certifications:
        missing_sections.append("Certifications")

    # 2. Technical Skill Coverage (20 pts)
    skill_count = len(confirmed_skills)
    categories = sorted({s.get("category", "Other") for s in confirmed_skills})
    category_counts: dict[str, int] = {}
    for s in confirmed_skills:
        cat = s.get("category", "Other")
        category_counts[cat] = category_counts.get(cat, 0) + 1

    # Up to 14 pts for quantity (caps at 10 distinct skills), up to 6 pts for breadth (3+ categories)
    qty_pts = min(14.0, (skill_count / 10.0) * 14.0)
    breadth_pts = min(6.0, (len(categories) / 3.0) * 6.0)
    skills_score = round(qty_pts + breadth_pts, 1)
    if skill_count == 0:
        missing_sections.append("Technical Skills")
        recommendations.append({
            "priority": "high",
            "area": "Skills",
            "message": "No recognizable technical skills were detected. Add a dedicated Technical Skills section.",
        })
    elif skill_count < 6:
        recommendations.append({
            "priority": "medium",
            "area": "Skills",
            "message": f"Only {skill_count} technical skill(s) identified. List core languages, frameworks, databases, and tools explicitly.",
        })
    elif len(categories) < 2:
        recommendations.append({
            "priority": "low",
            "area": "Skills",
            "message": "Broaden your skills section to cover complementary areas (e.g., databases, version control, or deployment tools).",
        })

    # 3. Project Descriptions (15 pts)
    proj_count = len(projects)
    proj_verbs = _count_action_verbs(projects)
    proj_metrics = _count_metrics(projects)
    if proj_count == 0:
        projects_score = 0.0
        missing_sections.append("Projects")
        recommendations.append({
            "priority": "high",
            "area": "Projects",
            "message": "Add 2–3 concrete projects explaining the problem, tech stack, and measurable outcome.",
        })
    else:
        desc_quality = sum(1 for p in projects if len((p.get("description") or "").split()) >= 12)
        projects_score = round(
            min(6.0, proj_count * 2.5)
            + min(4.0, (desc_quality / proj_count) * 4.0)
            + min(3.0, proj_verbs * 1.0)
            + min(2.0, proj_metrics * 1.0),
            1,
        )
        if proj_metrics == 0:
            recommendations.append({
                "priority": "medium",
                "area": "Projects",
                "message": "Quantify project impact where accurate (e.g., latency reduced, users served, dataset size, or accuracy).",
            })
        if proj_verbs < 2:
            recommendations.append({
                "priority": "low",
                "area": "Projects",
                "message": "Start project bullet points with strong action verbs such as Built, Engineered, Designed, or Optimized.",
            })

    # 4. Experience & Internships (15 pts)
    combined_exp = list(experience)
    # Include internship entries that are not already in experience
    existing_titles = {e.get("title", "").lower() for e in combined_exp}
    for intern in internships:
        if intern.get("title", "").lower() not in existing_titles:
            combined_exp.append(intern)

    exp_count = len(combined_exp)
    exp_verbs = _count_action_verbs(combined_exp)
    exp_metrics = _count_metrics(combined_exp)
    if exp_count == 0:
        experience_score = 0.0
        missing_sections.append("Experience / Internships")
        recommendations.append({
            "priority": "medium",
            "area": "Experience",
            "message": "No work experience or internships detected. If you are a student, highlight research, open-source, or team internships.",
        })
    else:
        has_dates = sum(1 for e in combined_exp if e.get("date_range"))
        experience_score = round(
            min(6.0, exp_count * 3.0)
            + min(4.0, (has_dates / exp_count) * 4.0)
            + min(3.0, exp_verbs * 1.0)
            + min(2.0, exp_metrics * 1.0),
            1,
        )
        if exp_metrics == 0:
            recommendations.append({
                "priority": "medium",
                "area": "Experience",
                "message": "Add measurable results to your experience bullet points (percentages, counts, or time saved).",
            })

    # 5. Education Details (10 pts)
    if not education:
        education_score = 0.0
        missing_sections.append("Education")
        recommendations.append({
            "priority": "high",
            "area": "Education",
            "message": "Include an Education section with degree, institution, graduation year, and CGPA (if strong).",
        })
    else:
        edu0 = education[0]
        edu_pts = 4.0
        if any(e.get("degree") for e in education):
            edu_pts += 2.5
        if any(e.get("graduation_year") for e in education):
            edu_pts += 2.0
        if any(e.get("cgpa") for e in education):
            edu_pts += 1.5
        else:
            recommendations.append({
                "priority": "low",
                "area": "Education",
                "message": "Include your CGPA or academic honors in your Education section if applicable.",
            })
        education_score = round(edu_pts, 1)
        _ = edu0

    # 6. Formatting & Readability (15 pts)
    word_count = int(layout_metrics.get("word_count", len(raw_text.split())))
    page_count = int(layout_metrics.get("page_count", 1))
    bullet_lines = int(layout_metrics.get("bullet_lines", 0))
    section_count = len(parsed_data.get("detected_sections", []))

    fmt_pts = 0.0
    if 250 <= word_count <= 950:
        fmt_pts += 5.0
    elif 120 <= word_count < 250 or 950 < word_count <= 1400:
        fmt_pts += 3.0
        recommendations.append({
            "priority": "medium",
            "area": "Formatting",
            "message": (
                f"Resume length is {word_count} words. Aim for 300–850 focused words for concise scannability."
            ),
        })
    else:
        fmt_pts += 1.0
        recommendations.append({
            "priority": "high",
            "area": "Formatting",
            "message": f"Resume length ({word_count} words) is outside the typical range (250–950 words).",
        })

    if page_count <= 2:
        fmt_pts += 3.0
    else:
        fmt_pts += 1.0
        recommendations.append({
            "priority": "medium",
            "area": "Formatting",
            "message": f"Resume spans {page_count} pages. Early-career resumes are usually strongest at 1–2 pages.",
        })

    if section_count >= 4:
        fmt_pts += 4.0
    elif section_count >= 2:
        fmt_pts += 2.5
    else:
        fmt_pts += 1.0
        recommendations.append({
            "priority": "high",
            "area": "Formatting",
            "message": "Use clear standard section headings (Education, Technical Skills, Projects, Experience).",
        })

    if bullet_lines >= 3:
        fmt_pts += 3.0
    else:
        fmt_pts += 1.0
        recommendations.append({
            "priority": "low",
            "area": "Formatting",
            "message": "Use concise bullet points instead of dense paragraphs to improve readability.",
        })

    formatting_score = round(fmt_pts, 1)

    total_score = round(
        completeness_score
        + skills_score
        + projects_score
        + experience_score
        + education_score
        + formatting_score,
        1,
    )

    priority_order = {"high": 0, "medium": 1, "low": 2}
    recommendations.sort(key=lambda r: priority_order.get(r["priority"], 3))

    return {
        "overall_score": total_score,
        "quality_tier": _tier_from_score(total_score),
        "methodology_note": (
            "Calculated deterministically using transparent weighted rules across six sections "
            "(Completeness 25, Technical Skills 20, Projects 15, Experience 15, Education 10, Formatting 15). "
            "No random scoring or guaranteed ATS pass claim is used."
        ),
        "sections": [
            {"key": "completeness", "label": "Completeness", "score": completeness_score, "max_score": 25},
            {"key": "skills", "label": "Technical Skills", "score": skills_score, "max_score": 20},
            {"key": "projects", "label": "Projects", "score": projects_score, "max_score": 15},
            {"key": "experience", "label": "Experience", "score": experience_score, "max_score": 15},
            {"key": "education", "label": "Education", "score": education_score, "max_score": 10},
            {"key": "formatting", "label": "Formatting & Readability", "score": formatting_score, "max_score": 15},
        ],
        "skill_distribution": [
            {"category": cat, "count": cnt}
            for cat, cnt in sorted(category_counts.items(), key=lambda x: (-x[1], x[0]))
        ],
        "signals": {
            "word_count": word_count,
            "page_count": page_count,
            "bullet_lines": bullet_lines,
            "technical_skill_count": skill_count,
            "soft_skill_count": len(soft_skills),
            "project_count": proj_count,
            "experience_count": exp_count,
            "education_count": len(education),
            "certification_count": len(certifications),
            "action_verb_hits": proj_verbs + exp_verbs,
            "quantified_metrics": proj_metrics + exp_metrics,
        },
        "missing_sections": missing_sections,
        "recommendations": recommendations,
    }
