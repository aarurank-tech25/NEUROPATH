"""Configurable AI Learning Assistant with graceful local fallback (no API keys in frontend)."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_settings


def _build_local_fallback_reply(
    *,
    message: str,
    context: dict[str, Any],
) -> str:
    lower = message.lower()
    course_title = context.get("course_title")
    lesson_title = context.get("lesson_title")
    missing_skills = context.get("missing_skills") or []
    next_lesson = context.get("next_lesson")
    last_quiz_mistakes = context.get("last_quiz_mistakes") or []

    if "quiz" in lower or "mistake" in lower or "wrong" in lower:
        if last_quiz_mistakes:
            joined = "; ".join(last_quiz_mistakes[:3])
            return (
                f"Reviewing your recent quiz misses: {joined}. "
                "Focus on why the correct option enforces correctness or security, then retake the quiz once ready."
            )
        return (
            "To improve quiz performance, review each question's explanation right after submitting and write "
            "a short 2-line summary of any concept you hesitated on before trying again."
        )

    if "practice" in lower or "exercise" in lower or "question" in lower:
        topic = lesson_title or course_title or (missing_skills[0] if missing_skills else "your current module")
        return (
            f"Quick practice prompt for **{topic}**:\n"
            f"1. Explain the core purpose of {topic} in two plain sentences.\n"
            f"2. Identify one real edge case or failure mode and how you would guard against it.\n"
            f"3. Build a minimal 15-line working example and verify it with one negative test case."
        )

    if "next" in lower or "recommend" in lower or "plan" in lower:
        if next_lesson:
            return (
                f"Your best next learning step is **{next_lesson}**. "
                "Complete the lesson, try its hands-on exercise, and mark it complete to update your progress and streak."
            )
        if missing_skills:
            top = ", ".join(missing_skills[:3])
            return (
                f"Based on your active career target, prioritize these missing skills next: **{top}**. "
                "Check the Personalized Roadmap tab for ordered milestones and matched courses."
            )
        return (
            "Start by enrolling in a course matched to your Top 5 career recommendation, or take a skill quiz "
            "to verify your current proficiency."
        )

    topic = lesson_title or course_title or "your learning path"
    skills_hint = (
        f" Key skills to keep in mind: {', '.join(missing_skills[:3])}."
        if missing_skills
        else ""
    )
    return (
        f"Here is a structured way to approach **{topic}** (local guidance mode — no external AI key configured):\n"
        f"- **Core idea:** Break the concept into inputs, rules/logic, and expected outputs.\n"
        f"- **How to apply it:** Connect it directly to a small feature or project milestone.{skills_hint}\n"
        f"- Ask me for *practice questions*, *quiz mistake explanations*, or your *next recommended activity*."
    )


async def generate_assistant_reply(
    *,
    message: str,
    context: dict[str, Any],
) -> dict[str, Any]:
    """Generate an assistant response using configured provider, or graceful fallback."""
    settings = get_settings()
    provider = (settings.ai_provider or "fallback").lower().strip()
    api_key = (settings.ai_api_key or "").strip()

    system_prompt = (
        "You are the NEUROPATH Learning Assistant, a concise, accurate, beginner-friendly technical mentor. "
        "Base your guidance only on the provided student context. Never fabricate external URLs, grades, or certifications."
    )
    context_summary = (
        f"Course: {context.get('course_title') or 'N/A'}\n"
        f"Lesson: {context.get('lesson_title') or 'N/A'}\n"
        f"Missing skills: {', '.join(context.get('missing_skills') or []) or 'None listed'}\n"
        f"Next lesson: {context.get('next_lesson') or 'N/A'}"
    )

    if provider == "openai" and api_key:
        url = (settings.ai_base_url or "https://api.openai.com/v1").rstrip("/") + "/chat/completions"
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": settings.ai_model or "gpt-4o-mini",
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": f"Context:\n{context_summary}\n\nQuestion: {message}"},
                        ],
                        "max_tokens": 450,
                        "temperature": 0.4,
                    },
                )
            resp.raise_for_status()
            data = resp.json()
            reply = data["choices"][0]["message"]["content"].strip()
            return {"reply": reply, "provider": "openai", "fallback_used": False, "notice": None}
        except Exception:
            fallback = _build_local_fallback_reply(message=message, context=context)
            return {
                "reply": fallback,
                "provider": "local_fallback",
                "fallback_used": True,
                "notice": "External AI provider is currently unavailable; served contextual local guidance instead.",
            }

    fallback = _build_local_fallback_reply(message=message, context=context)
    return {
        "reply": fallback,
        "provider": "local_fallback",
        "fallback_used": True,
        "notice": None,
    }
