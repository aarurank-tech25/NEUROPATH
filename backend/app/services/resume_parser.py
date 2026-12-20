"""Deterministic section parsing and information extraction for resumes."""

from __future__ import annotations

import re
from typing import Any

from app.services.skill_dictionary import identify_soft_skills, identify_technical_skills

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{3,5}\)?[\s\-]?)?\d{3,5}[\s\-]?\d{4}\b")
LINKEDIN_RE = re.compile(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9\-_%]+/?", re.IGNORECASE)
GITHUB_RE = re.compile(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9\-_]+/?", re.IGNORECASE)

DEGREE_RE = re.compile(
    r"\b(?:B\.?\s?Tech|M\.?\s?Tech|B\.?\s?E\.?|M\.?\s?E\.?|B\.?\s?Sc|M\.?\s?Sc|BCA|MCA|BBA|MBA|Ph\.?\s?D|Bachelor(?:'s)?|Master(?:'s)?|Diploma)\b",
    re.IGNORECASE,
)
CGPA_RE = re.compile(r"\b(?:CGPA|GPA)[:\s\-]*([0-9](?:\.[0-9]{1,2})?)\s*(?:/\s*(?:10|4)(?:\.0+)?)?", re.IGNORECASE)
YEAR_RE = re.compile(r"\b(19[89]\d|20[0-3]\d)\b")

SECTION_PATTERNS: dict[str, tuple[str, ...]] = {
    "summary": ("summary", "objective", "professional summary", "profile", "about me"),
    "education": ("education", "academic background", "academics", "qualifications"),
    "skills": ("skills", "technical skills", "core competencies", "technologies", "tech stack"),
    "projects": ("projects", "academic projects", "personal projects", "key projects", "selected projects"),
    "internships": ("internships", "internship experience", "industrial training", "training"),
    "experience": (
        "experience",
        "work experience",
        "professional experience",
        "employment history",
        "career history",
    ),
    "certifications": ("certifications", "certificates", "licenses & certifications", "courses & certifications", "achievements"),
}

DATE_RANGE_RE = re.compile(
    r"(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|\d{4})\s*(?:-|–|—|to)\s*(?:Present|Current|Now|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|\d{4})",
    re.IGNORECASE,
)


def _match_heading(line: str) -> str | None:
    stripped = re.sub(r"[:\-–—•|]+$", "", line.strip()).strip()
    if not stripped or len(stripped) > 48:
        return None
    # Headings rarely contain punctuation like periods or commas
    if stripped.count(",") > 0 or len(stripped.split()) > 5:
        return None
    lowered = stripped.lower()
    for section, aliases in SECTION_PATTERNS.items():
        if lowered in aliases:
            return section
    return None


def _split_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {"header": []}
    current = "header"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            if sections[current] and sections[current][-1] != "":
                sections[current].append("")
            continue
        heading = _match_heading(line)
        if heading is not None:
            current = heading
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return sections


def _extract_name(header_lines: list[str], email: str | None) -> str | None:
    for line in header_lines[:5]:
        cleaned = line.strip()
        if not cleaned or len(cleaned) > 60:
            continue
        if "@" in cleaned or "http" in cleaned.lower() or "linkedin" in cleaned.lower() or "github" in cleaned.lower():
            continue
        if sum(ch.isdigit() for ch in cleaned) >= 3:
            continue
        if _match_heading(cleaned) is not None:
            continue
        words = cleaned.split()
        if 1 <= len(words) <= 5 and all(re.match(r"^[A-Za-z][A-Za-z.'\-]*$", w) for w in words):
            return cleaned
    if email:
        local = email.split("@")[0].replace(".", " ").replace("_", " ").replace("-", " ")
        tokens = [t.capitalize() for t in local.split() if t.isalpha()]
        if tokens:
            return " ".join(tokens)
    return None


def _chunk_entries(lines: list[str], max_entries: int = 8) -> list[dict[str, Any]]:
    """Group non-empty lines into structured entry blocks (title + details)."""
    cleaned_blocks: list[list[str]] = []
    current_block: list[str] = []

    for line in lines:
        if not line.strip():
            if current_block:
                cleaned_blocks.append(current_block)
                current_block = []
            continue
        # Start a new block on clear title lines containing date ranges when prior block has content
        if current_block and DATE_RANGE_RE.search(line) and not line.lstrip().startswith(("•", "-", "*")) and len(current_block) >= 2:
            cleaned_blocks.append(current_block)
            current_block = [line.strip()]
            continue
        current_block.append(line.strip())

    if current_block:
        cleaned_blocks.append(current_block)

    # If everything landed in one long block, split by non-bullet lines that look like titles
    if len(cleaned_blocks) == 1 and len(cleaned_blocks[0]) > 4:
        split_blocks: list[list[str]] = []
        buf: list[str] = []
        for line in cleaned_blocks[0]:
            is_bullet = line.lstrip().startswith(("•", "-", "*", "▪", "◦"))
            if not is_bullet and buf and len(buf) >= 2 and len(line) < 95:
                split_blocks.append(buf)
                buf = [line]
            else:
                buf.append(line)
        if buf:
            split_blocks.append(buf)
        cleaned_blocks = split_blocks

    entries: list[dict[str, Any]] = []
    for block in cleaned_blocks[:max_entries]:
        title = block[0].lstrip("•-*▪◦ ").strip()[:160]
        details = [ln.lstrip("•-*▪◦ ").strip() for ln in block[1:] if ln.strip()]
        full_text = " ".join([title, *details])
        date_match = DATE_RANGE_RE.search(full_text)
        entries.append(
            {
                "title": title,
                "date_range": date_match.group(0) if date_match else None,
                "description": " ".join(details)[:700] if details else "",
                "bullets": details[:8],
            }
        )
    return entries


def _normalize_url(raw: str | None) -> str | None:
    if not raw:
        return None
    cleaned = raw.strip().rstrip(".,;)")
    if not cleaned.lower().startswith(("http://", "https://")):
        return f"https://{cleaned}"
    return cleaned


def _parse_education(lines: list[str]) -> list[dict[str, Any]]:
    entries = _chunk_entries(lines, max_entries=6)
    results: list[dict[str, Any]] = []
    for entry in entries:
        combined = f"{entry['title']} {entry['description']}".strip()
        deg = DEGREE_RE.search(combined)
        cgpa = CGPA_RE.search(combined)
        years = YEAR_RE.findall(combined)
        results.append(
            {
                "title": entry["title"],
                "degree": deg.group(0) if deg else None,
                "cgpa": cgpa.group(1) if cgpa else None,
                "graduation_year": years[-1] if years else None,
                "details": entry["description"] or None,
            }
        )
    return results


def _parse_certifications(lines: list[str]) -> list[str]:
    items: list[str] = []
    for line in lines:
        cleaned = line.lstrip("•-*▪◦ ").strip()
        if not cleaned or len(cleaned) < 4:
            continue
        if cleaned not in items:
            items.append(cleaned[:180])
        if len(items) >= 12:
            break
    return items


def parse_resume_information(text: str) -> dict[str, Any]:
    sections = _split_sections(text)
    header_lines = sections.get("header", [])
    full_header_text = "\n".join(header_lines[:10])

    email_match = EMAIL_RE.search(text)
    email = email_match.group(0) if email_match else None

    phone_match = PHONE_RE.search(full_header_text) or PHONE_RE.search(text)
    phone = phone_match.group(0).strip() if phone_match else None

    linkedin_match = LINKEDIN_RE.search(text)
    github_match = GITHUB_RE.search(text)

    name = _extract_name(header_lines, email)
    technical_skills = identify_technical_skills(text)
    soft_skills = identify_soft_skills(text)

    education_entries = _parse_education(sections.get("education", []))
    project_entries = _chunk_entries(sections.get("projects", []))
    internship_entries = _chunk_entries(sections.get("internships", []))
    experience_entries = _chunk_entries(sections.get("experience", []))
    certifications = _parse_certifications(sections.get("certifications", []))

    # Also detect internships mentioned inside the Experience section without duplicating
    if not internship_entries and experience_entries:
        detected_interns = [
            entry for entry in experience_entries if "intern" in f"{entry['title']} {entry['description']}".lower()
        ]
        if detected_interns:
            internship_entries = detected_interns

    summary_lines = [ln.strip() for ln in sections.get("summary", []) if ln.strip()]
    summary = " ".join(summary_lines)[:600] if summary_lines else None

    detected_sections = sorted(
        key for key, vals in sections.items() if key != "header" and any(v.strip() for v in vals)
    )

    return {
        "name": name,
        "contact": {
            "email": email,
            "phone": phone,
            "linkedin_url": _normalize_url(linkedin_match.group(0)) if linkedin_match else None,
            "github_url": _normalize_url(github_match.group(0)) if github_match else None,
        },
        "summary": summary,
        "education": education_entries,
        "technical_skills": technical_skills,
        "soft_skills": soft_skills,
        "projects": project_entries,
        "internships": internship_entries,
        "experience": experience_entries,
        "certifications": certifications,
        "detected_sections": detected_sections,
    }
