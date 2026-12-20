"""Idempotent seed for the normalized NEUROPATH careers & career_skills taxonomy."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.career import Career, CareerSkill
from app.models.skill import Skill
from app.services.skill_dictionary import normalize_skill_name

# (slug, title, domain, experience_level, growth_outlook, description, skills[(name, weight, level, is_core)])
CAREER_TAXONOMY = [
    {
        "slug": "backend-engineer",
        "title": "Backend Engineer",
        "domain": "Software Engineering",
        "experience_level": "Entry to Mid",
        "growth_outlook": "Strong",
        "description": "Designs APIs, databases, authentication systems, and scalable server-side services.",
        "skills": [
            ("Python", "1.50", 4, True),
            ("SQL", "1.40", 4, True),
            ("PostgreSQL", "1.30", 4, True),
            ("REST APIs", "1.30", 4, True),
            ("FastAPI", "1.00", 3, True),
            ("Git", "1.00", 3, True),
            ("Docker", "1.00", 3, True),
            ("Redis", "0.80", 3, False),
            ("Linux", "0.80", 3, False),
            ("CI/CD", "0.80", 3, False),
            ("System Design", "0.90", 3, False),
            ("Pytest", "0.70", 3, False),
        ],
    },
    {
        "slug": "frontend-engineer",
        "title": "Frontend Engineer",
        "domain": "Software Engineering",
        "experience_level": "Entry to Mid",
        "growth_outlook": "Strong",
        "description": "Builds accessible, responsive, high-performance web interfaces and design systems.",
        "skills": [
            ("JavaScript", "1.50", 4, True),
            ("TypeScript", "1.40", 4, True),
            ("React", "1.50", 4, True),
            ("HTML", "1.10", 4, True),
            ("CSS", "1.20", 4, True),
            ("Git", "1.00", 3, True),
            ("REST APIs", "1.00", 3, True),
            ("Tailwind CSS", "0.70", 3, False),
            ("Redux", "0.70", 3, False),
            ("Vite", "0.60", 2, False),
            ("Jest", "0.80", 3, False),
            ("UI/UX Design", "0.80", 3, False),
        ],
    },
    {
        "slug": "full-stack-engineer",
        "title": "Full-Stack Engineer",
        "domain": "Software Engineering",
        "experience_level": "Entry to Mid",
        "growth_outlook": "Very Strong",
        "description": "Delivers end-to-end product features across UI, API services, databases, and deployment.",
        "skills": [
            ("JavaScript", "1.30", 4, True),
            ("TypeScript", "1.30", 4, True),
            ("React", "1.30", 4, True),
            ("Python", "1.20", 3, True),
            ("Node.js", "1.10", 3, True),
            ("SQL", "1.20", 3, True),
            ("PostgreSQL", "1.10", 3, True),
            ("REST APIs", "1.20", 4, True),
            ("Git", "1.00", 3, True),
            ("Docker", "0.90", 3, False),
            ("CI/CD", "0.70", 3, False),
            ("AWS", "0.70", 2, False),
        ],
    },
    {
        "slug": "data-scientist",
        "title": "Data Scientist",
        "domain": "Data & AI",
        "experience_level": "Entry to Mid",
        "growth_outlook": "Very Strong",
        "description": "Builds predictive models, conducts statistical experiments, and turns data into decisions.",
        "skills": [
            ("Python", "1.50", 4, True),
            ("SQL", "1.30", 4, True),
            ("Statistics", "1.40", 4, True),
            ("Machine Learning", "1.50", 4, True),
            ("Pandas", "1.20", 4, True),
            ("NumPy", "1.10", 3, True),
            ("scikit-learn", "1.20", 3, True),
            ("Data Visualization", "0.90", 3, False),
            ("Matplotlib", "0.70", 3, False),
            ("PyTorch", "0.80", 3, False),
            ("Git", "0.80", 3, False),
        ],
    },
    {
        "slug": "data-analyst",
        "title": "Data Analyst",
        "domain": "Data & AI",
        "experience_level": "Entry Level",
        "growth_outlook": "Strong",
        "description": "Analyzes business metrics, builds dashboards, and communicates actionable insights.",
        "skills": [
            ("SQL", "1.50", 4, True),
            ("Excel", "1.20", 4, True),
            ("Data Visualization", "1.30", 4, True),
            ("Python", "1.10", 3, True),
            ("Statistics", "1.20", 3, True),
            ("Power BI", "1.00", 3, False),
            ("Tableau", "1.00", 3, False),
            ("Pandas", "0.90", 3, False),
            ("PostgreSQL", "0.80", 3, False),
            ("ETL Pipelines", "0.70", 2, False),
        ],
    },
    {
        "slug": "ml-engineer",
        "title": "Machine Learning Engineer",
        "domain": "Data & AI",
        "experience_level": "Mid Level",
        "growth_outlook": "Very Strong",
        "description": "Productionizes machine learning systems, model pipelines, and inference APIs at scale.",
        "skills": [
            ("Python", "1.50", 4, True),
            ("Machine Learning", "1.50", 4, True),
            ("Deep Learning", "1.20", 4, True),
            ("PyTorch", "1.30", 3, True),
            ("scikit-learn", "1.10", 3, True),
            ("Docker", "1.10", 3, True),
            ("SQL", "0.90", 3, True),
            ("FastAPI", "0.90", 3, False),
            ("AWS", "0.80", 3, False),
            ("Kubernetes", "0.80", 2, False),
            ("Git", "0.90", 3, False),
            ("NLP", "0.70", 3, False),
        ],
    },
    {
        "slug": "cloud-devops-engineer",
        "title": "Cloud & DevOps Engineer",
        "domain": "Cloud & Infrastructure",
        "experience_level": "Entry to Mid",
        "growth_outlook": "Strong",
        "description": "Automates cloud infrastructure, CI/CD pipelines, monitoring, and reliable deployments.",
        "skills": [
            ("Linux", "1.50", 4, True),
            ("Docker", "1.50", 4, True),
            ("CI/CD", "1.40", 4, True),
            ("AWS", "1.30", 3, True),
            ("Git", "1.10", 3, True),
            ("Bash", "1.10", 3, True),
            ("Kubernetes", "1.20", 3, False),
            ("Terraform", "1.10", 3, False),
            ("Python", "0.90", 3, False),
            ("Nginx", "0.70", 2, False),
            ("Google Cloud", "0.70", 2, False),
        ],
    },
    {
        "slug": "cybersecurity-analyst",
        "title": "Cybersecurity Analyst",
        "domain": "Security",
        "experience_level": "Entry to Mid",
        "growth_outlook": "Very Strong",
        "description": "Protects networks, applications, and cloud resources through auditing and incident response.",
        "skills": [
            ("Network Security", "1.50", 4, True),
            ("Linux", "1.30", 4, True),
            ("OWASP", "1.30", 3, True),
            ("Python", "1.00", 3, True),
            ("Wireshark", "1.10", 3, False),
            ("SIEM", "1.10", 3, False),
            ("Bash", "0.90", 3, False),
            ("SQL", "0.80", 2, False),
            ("AWS", "0.80", 2, False),
            ("Docker", "0.70", 2, False),
        ],
    },
    {
        "slug": "mobile-developer",
        "title": "Mobile App Developer",
        "domain": "Software Engineering",
        "experience_level": "Entry to Mid",
        "growth_outlook": "Strong",
        "description": "Develops responsive cross-platform or native mobile applications for iOS and Android.",
        "skills": [
            ("Flutter", "1.20", 3, True),
            ("React Native", "1.20", 3, True),
            ("TypeScript", "1.10", 3, True),
            ("REST APIs", "1.20", 4, True),
            ("Git", "1.00", 3, True),
            ("Kotlin", "1.00", 3, False),
            ("Swift", "1.00", 3, False),
            ("Firebase", "0.90", 3, False),
            ("SQLite", "0.70", 2, False),
            ("UI/UX Design", "0.90", 3, False),
        ],
    },
    {
        "slug": "product-manager",
        "title": "Technical Product Manager",
        "domain": "Product & Strategy",
        "experience_level": "Entry to Mid",
        "growth_outlook": "Strong",
        "description": "Translates user needs and technical constraints into prioritized product roadmaps.",
        "skills": [
            ("Product Strategy", "1.50", 4, True),
            ("Agile / Scrum", "1.30", 4, True),
            ("SQL", "1.10", 3, True),
            ("Data Visualization", "1.00", 3, True),
            ("Figma", "1.00", 3, False),
            ("Jira", "0.90", 3, False),
            ("UI/UX Design", "1.00", 3, False),
            ("Excel", "0.90", 3, False),
            ("Statistics", "0.80", 2, False),
            ("REST APIs", "0.70", 2, False),
        ],
    },
]


def seed_careers(db: Session) -> dict[str, int]:
    created_careers = 0
    created_skills = 0
    created_links = 0

    for item in CAREER_TAXONOMY:
        career = db.execute(
            select(Career).where(Career.slug == item["slug"])
        ).scalar_one_or_none()
        if career is None:
            career = Career(
                slug=item["slug"],
                title=item["title"],
                domain=item["domain"],
                experience_level=item["experience_level"],
                growth_outlook=item["growth_outlook"],
                description=item["description"],
            )
            db.add(career)
            db.flush()
            created_careers += 1

        for raw_name, weight, req_level, is_core in item["skills"]:
            canonical, category = normalize_skill_name(raw_name)
            skill = db.execute(
                select(Skill).where(func.lower(Skill.name) == canonical.lower())
            ).scalar_one_or_none()
            if skill is None:
                skill = Skill(name=canonical, category=category)
                db.add(skill)
                db.flush()
                created_skills += 1

            link = db.execute(
                select(CareerSkill).where(
                    CareerSkill.career_id == career.id,
                    CareerSkill.skill_id == skill.id,
                )
            ).scalar_one_or_none()
            if link is None:
                link = CareerSkill(
                    career_id=career.id,
                    skill_id=skill.id,
                    importance_weight=Decimal(weight),
                    required_level=req_level,
                    is_core=is_core,
                )
                db.add(link)
                created_links += 1

    db.commit()
    return {
        "created_careers": created_careers,
        "created_skills": created_skills,
        "created_links": created_links,
    }


if __name__ == "__main__":
    with SessionLocal() as session:
        stats = seed_careers(session)
        print("Career taxonomy seed complete:", stats)
