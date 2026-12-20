from app.models.assessment import CareerAssessment
from app.models.profile import Profile


def compute_profile_completion(
    profile: Profile | None,
    skills_count: int,
    experiences_count: int,
    assessment: CareerAssessment | None,
) -> tuple[int, list[str]]:
    """Compute weighted profile completion from persisted PostgreSQL records."""
    if profile is None:
        return 0, [
            "Personal details",
            "Education",
            "Technical skills",
            "Soft skills & interests",
            "Career goals & domains",
            "Experience or internships",
            "Career assessment",
        ]

    checks: list[tuple[str, int, bool]] = [
        (
            "Personal details",
            15,
            bool((profile.headline or "").strip() and (profile.location or "").strip()),
        ),
        (
            "Education",
            20,
            bool(
                (profile.degree or "").strip()
                and (profile.department or "").strip()
                and (profile.college or "").strip()
                and profile.graduation_year is not None
            ),
        ),
        ("Technical skills", 20, skills_count > 0),
        (
            "Soft skills & interests",
            10,
            bool((profile.soft_skills or []) and (profile.interests or [])),
        ),
        (
            "Career goals & domains",
            15,
            bool(
                ((profile.career_goals or "").strip() or (profile.target_role or "").strip())
                and (profile.preferred_domains or [])
            ),
        ),
        ("Experience or internships", 10, experiences_count > 0),
        (
            "Career assessment",
            10,
            assessment is not None and assessment.status == "completed",
        ),
    ]

    score = sum(weight for _, weight, done in checks if done)
    missing = [label for label, _, done in checks if not done]
    return score, missing
