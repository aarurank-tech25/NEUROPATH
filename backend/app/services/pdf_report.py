"""Professional PDF report generator for NEUROPATH Resume Analysis."""

from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

NAVY = colors.HexColor("#12233B")
TEAL = colors.HexColor("#2A7478")
IVORY = colors.HexColor("#F7F5F0")
BORDER = colors.HexColor("#DCD6CA")
INK = colors.HexColor("#1B2430")
MUTED = colors.HexColor("#5B6675")
WHITE = colors.white


def _esc(value: Any) -> str:
    text = str(value or "")
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def generate_resume_report_pdf(
    *,
    user_name: str,
    user_email: str,
    resume_title: str,
    original_filename: str,
    analyzed_at: datetime | None,
    parsed_data: dict[str, Any],
    confirmed_skills: list[dict[str, Any]],
    analysis_results: dict[str, Any],
    career_match: dict[str, Any] | None,
) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title=f"NEUROPATH Resume Analysis - {resume_title}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "NPTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=19,
        leading=23,
        textColor=NAVY,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "NPSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=MUTED,
        spaceAfter=10,
    )
    section_style = ParagraphStyle(
        "NPSection",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        leading=16,
        textColor=NAVY,
        spaceBefore=14,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "NPBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=13.5,
        textColor=INK,
        spaceAfter=4,
    )
    small_style = ParagraphStyle(
        "NPSmall",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11.5,
        textColor=MUTED,
        spaceAfter=4,
    )

    story: list[Any] = []

    # Header Banner
    banner_table = Table(
        [
            [
                Paragraph(
                    "<font color='#F7F5F0'><b>NEUROPATH</b> &nbsp;|&nbsp; RESUME &amp; CAREER ANALYSIS REPORT</font>",
                    ParagraphStyle(
                        "BannerLeft",
                        fontName="Helvetica-Bold",
                        fontSize=10,
                        textColor=IVORY,
                    ),
                ),
                Paragraph(
                    f"<font color='#9AD0D2'>{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}</font>",
                    ParagraphStyle(
                        "BannerRight",
                        fontName="Helvetica",
                        fontSize=8.5,
                        alignment=2,
                        textColor=IVORY,
                    ),
                ),
            ]
        ],
        colWidths=[4.7 * inch, 2.5 * inch],
    )
    banner_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    story.append(banner_table)
    story.append(Spacer(1, 12))

    story.append(Paragraph(_esc(resume_title), title_style))
    analyzed_str = (
        analyzed_at.strftime("%Y-%m-%d %H:%M UTC")
        if analyzed_at
        else "N/A"
    )
    story.append(
        Paragraph(
            f"Candidate: <b>{_esc(user_name)}</b> ({_esc(user_email)}) &nbsp;|&nbsp; "
            f"File: {_esc(original_filename)} &nbsp;|&nbsp; Analyzed: {analyzed_str}",
            subtitle_style,
        )
    )
    story.append(HRFlowable(width="100%", thickness=1, color=BORDER, spaceAfter=10))

    # Summary KPI strip
    overall = analysis_results.get("overall_score", 0)
    tier = analysis_results.get("quality_tier", "N/A")
    signals = analysis_results.get("signals", {})
    match_score_str = (
        f"{career_match.get('match_score', 0)}%"
        if career_match
        else "Not Selected"
    )
    match_career_str = (
        career_match.get("career_title", "None")
        if career_match
        else "Select target career"
    )

    kpi_table = Table(
        [
            [
                Paragraph(f"<b>Resume Quality</b><br/><font size='15' color='#12233B'>{overall} / 100</font><br/><font size='8' color='#2A7478'>{_esc(tier)}</font>", body_style),
                Paragraph(f"<b>Confirmed Skills</b><br/><font size='15' color='#12233B'>{len(confirmed_skills)}</font><br/><font size='8' color='#5B6675'>Technical skills</font>", body_style),
                Paragraph(f"<b>Word / Page Count</b><br/><font size='15' color='#12233B'>{signals.get('word_count', 0)}w / {signals.get('page_count', 1)}p</font><br/><font size='8' color='#5B6675'>{signals.get('project_count', 0)} projects, {signals.get('experience_count', 0)} exp.</font>", body_style),
                Paragraph(f"<b>Career Match</b><br/><font size='15' color='#2A7478'>{_esc(match_score_str)}</font><br/><font size='8' color='#5B6675'>{_esc(match_career_str)}</font>", body_style),
            ]
        ],
        colWidths=[1.8 * inch] * 4,
    )
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), IVORY),
                ("BOX", (0, 0), (-1, -1), 0.75, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(kpi_table)
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(_esc(analysis_results.get("methodology_note", "")), small_style)
    )

    # Section Breakdown Table
    story.append(Paragraph("1. Resume Quality Breakdown", section_style))
    sec_rows = [["Section", "Score", "Max", "Ratio"]]
    for sec in analysis_results.get("sections", []):
        s_val = sec.get("score", 0)
        s_max = sec.get("max_score", 1)
        pct = round((float(s_val) / float(s_max)) * 100) if s_max else 0
        sec_rows.append([sec.get("label", ""), str(s_val), str(s_max), f"{pct}%"])

    sec_table = Table(sec_rows, colWidths=[3.4 * inch, 1.2 * inch, 1.2 * inch, 1.4 * inch])
    sec_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, IVORY]),
                ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ]
        )
    )
    story.append(sec_table)

    # Extracted Profile & Skills
    story.append(Paragraph("2. Extracted Information & Confirmed Skills", section_style))
    contact = parsed_data.get("contact", {})
    story.append(
        Paragraph(
            f"<b>Detected Name:</b> {_esc(parsed_data.get('name') or 'Not detected')} &nbsp;|&nbsp; "
            f"<b>Email:</b> {_esc(contact.get('email') or 'Not detected')} &nbsp;|&nbsp; "
            f"<b>Phone:</b> {_esc(contact.get('phone') or 'Not detected')}",
            body_style,
        )
    )
    links = []
    if contact.get("linkedin_url"):
        links.append(f"LinkedIn: {_esc(contact['linkedin_url'])}")
    if contact.get("github_url"):
        links.append(f"GitHub: {_esc(contact['github_url'])}")
    if links:
        story.append(Paragraph(" &nbsp;|&nbsp; ".join(links), body_style))

    if confirmed_skills:
        by_cat: dict[str, list[str]] = {}
        for sk in confirmed_skills:
            by_cat.setdefault(sk.get("category", "Other"), []).append(sk.get("name", ""))
        for cat, names in sorted(by_cat.items()):
            story.append(
                Paragraph(f"<b>{_esc(cat)}:</b> {_esc(', '.join(names))}", body_style)
            )
    else:
        story.append(Paragraph("No technical skills confirmed.", body_style))

    # Career Match & Skill Gaps
    if career_match:
        story.append(
            Paragraph(
                f"3. Career Match Analysis — {_esc(career_match.get('career_title'))}",
                section_style,
            )
        )
        story.append(
            Paragraph(
                f"<b>Readiness:</b> {_esc(career_match.get('readiness_level'))} "
                f"({career_match.get('skill_coverage_percent', 0)}% weighted skill coverage, "
                f"{career_match.get('matched_skill_count', 0)}/{career_match.get('total_required_skills', 0)} skills matched). "
                f"{_esc(career_match.get('readiness_note', ''))}",
                body_style,
            )
        )
        matched_names = [s.get("name", "") for s in career_match.get("matching_skills", [])]
        missing_names = [
            f"{s.get('name', '')}{' (Core)' if s.get('is_core') else ''}"
            for s in career_match.get("missing_skills", [])
        ]
        story.append(
            Paragraph(
                f"<b>Matching Skills:</b> {_esc(', '.join(matched_names) or 'None')}",
                body_style,
            )
        )
        story.append(
            Paragraph(
                f"<b>Missing Skills:</b> {_esc(', '.join(missing_names) or 'None — all required skills covered')}",
                body_style,
            )
        )
        for rec in career_match.get("recommendations", []):
            story.append(Paragraph(f"• {_esc(rec)}", body_style))

    # Quality Recommendations
    section_num = "4" if career_match else "3"
    story.append(Paragraph(f"{section_num}. Actionable Improvement Recommendations", section_style))
    missing_sec = analysis_results.get("missing_sections", [])
    if missing_sec:
        story.append(
            Paragraph(
                f"<b>Missing / Recommended Sections:</b> {_esc(', '.join(missing_sec))}",
                body_style,
            )
        )
    recs = analysis_results.get("recommendations", [])
    if recs:
        for rec in recs:
            prio = str(rec.get("priority", "medium")).upper()
            area = rec.get("area", "General")
            msg = rec.get("message", "")
            story.append(
                Paragraph(f"<b>[{_esc(prio)} · {_esc(area)}]</b> {_esc(msg)}", body_style)
            )
    else:
        story.append(
            Paragraph("All evaluated structural sections and quality checks are well-covered.", body_style)
        )

    doc.build(story)
    return buffer.getvalue()
