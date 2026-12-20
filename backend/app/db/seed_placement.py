"""Idempotent seed for Phase 6 Placement Ecosystem (clearly labeled as sample/demo data)."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.career import Career
from app.models.placement import CompanyProfile, JobListing, TechAssessment

COMPANIES_DATA = [
    {
        "slug": "acme-cloud-systems",
        "name": "Acme Cloud Systems (Sample)",
        "industry": "Cloud Software & SaaS",
        "description": "Sample enterprise SaaS profile representing typical backend and cloud hiring patterns.",
        "source_type": "sample",
        "interview_rounds": [
            "Online Coding & SQL Screening (60 min)",
            "Technical Round 1: APIs, Databases & DSA (45 min)",
            "Technical Round 2: System Design & Projects (45 min)",
            "HR & Culture Fit Discussion (30 min)",
        ],
        "technical_topics": ["REST APIs", "PostgreSQL Indexing", "Docker Basics", "Data Structures", "JWT Authentication"],
        "hr_questions": [
            "Tell me about a challenging bug you diagnosed and how you resolved it.",
            "How do you prioritize tasks when facing competing deadlines?",
            "Why are you interested in backend and cloud engineering roles?",
        ],
        "assessment_tips": [
            "Practice writing parameterized SQL joins and GROUP BY queries.",
            "Be ready to explain trade-offs in your past project architecture.",
        ],
    },
    {
        "slug": "veridian-data-labs",
        "name": "Veridian Data Labs (Sample)",
        "industry": "Analytics & Applied AI",
        "description": "Sample analytics and ML organization profile illustrating data science interview preparation.",
        "source_type": "sample",
        "interview_rounds": [
            "Statistics & Python Screening (45 min)",
            "Case Study: Data Cleaning & Modeling (60 min)",
            "Technical Deep Dive: Project Walkthrough (45 min)",
            "Managerial & Communication Round (30 min)",
        ],
        "technical_topics": ["Statistics & Probability", "SQL Window Functions", "scikit-learn Pipelines", "Feature Engineering", "Model Evaluation Metrics"],
        "hr_questions": [
            "Describe a project where data changed your initial assumption.",
            "How would you explain model accuracy vs. recall to a non-technical stakeholder?",
        ],
        "assessment_tips": [
            "Watch for data leakage when discussing cross-validation.",
            "Always tie evaluation metrics to the underlying business cost.",
        ],
    },
    {
        "slug": "horizon-digital-product",
        "name": "Horizon Digital Product (Sample)",
        "industry": "Consumer Web & FinTech",
        "description": "Sample product engineering company profile focused on React, TypeScript, and full-stack delivery.",
        "source_type": "sample",
        "interview_rounds": [
            "Frontend Coding Challenge (60 min)",
            "Technical Round: React, State & API Integration (45 min)",
            "Cross-Functional Collaboration Round (30 min)",
        ],
        "technical_topics": ["React Hooks", "TypeScript Generics", "Accessibility (ARIA)", "Responsive CSS", "Async Error Handling"],
        "hr_questions": [
            "Tell us about a feature you built with the end user specifically in mind.",
            "How do you respond to constructive code review feedback?",
        ],
        "assessment_tips": [
            "Handle loading, empty, and error states cleanly in UI exercises.",
            "Keep component props strictly typed and focused.",
        ],
    },
]

JOBS_DATA = [
    {
        "slug": "sample-backend-swe-intern",
        "company_slug": "acme-cloud-systems",
        "career_slug": "backend-engineer",
        "title": "Backend Engineering Intern (Sample)",
        "listing_type": "internship",
        "role_category": "Software Engineering",
        "location": "Bengaluru",
        "work_mode": "Hybrid",
        "experience_level": "Entry Level",
        "min_cgpa": "7.00",
        "salary_min": 35000,
        "salary_max": 50000,
        "currency": "INR",
        "description": "Sample internship listing: assist in building Python/FastAPI REST APIs, writing PostgreSQL migrations, and adding automated tests.",
        "required_skills": ["Python", "SQL", "PostgreSQL", "REST APIs", "Git"],
        "preferred_skills": ["FastAPI", "Docker", "Pytest", "Redis"],
        "eligibility": "B.Tech / B.E / M.Sc CS/IT students graduating 2026–2028",
        "days_until_deadline": 30,
    },
    {
        "slug": "sample-backend-engineer-fte",
        "company_slug": "acme-cloud-systems",
        "career_slug": "backend-engineer",
        "title": "Junior Backend Engineer (Sample)",
        "listing_type": "full_time",
        "role_category": "Software Engineering",
        "location": "Bengaluru",
        "work_mode": "Hybrid",
        "experience_level": "Entry to Mid",
        "min_cgpa": "7.50",
        "salary_min": 900000,
        "salary_max": 1400000,
        "currency": "INR",
        "description": "Sample full-time role: design, test, and maintain reliable API services backed by PostgreSQL and Docker.",
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "SQL", "Docker", "Git", "REST APIs"],
        "preferred_skills": ["CI/CD", "Linux", "Redis", "System Design", "Kubernetes"],
        "eligibility": "0–2 years experience; degree in CS, IT, or equivalent portfolio",
        "days_until_deadline": 45,
    },
    {
        "slug": "sample-data-scientist-fte",
        "company_slug": "veridian-data-labs",
        "career_slug": "data-scientist",
        "title": "Associate Data Scientist (Sample)",
        "listing_type": "full_time",
        "role_category": "Data & AI",
        "location": "Hyderabad",
        "work_mode": "Remote",
        "experience_level": "Entry Level",
        "min_cgpa": "7.50",
        "salary_min": 850000,
        "salary_max": 1300000,
        "currency": "INR",
        "description": "Sample full-time role: analyze tabular datasets, build predictive ML pipelines, and present measurable insights.",
        "required_skills": ["Python", "SQL", "Statistics", "Machine Learning", "Pandas", "scikit-learn"],
        "preferred_skills": ["NumPy", "PyTorch", "Data Visualization", "Git"],
        "eligibility": "Quantitative STEM degree or equivalent applied ML projects",
        "days_until_deadline": 40,
    },
    {
        "slug": "sample-frontend-intern",
        "company_slug": "horizon-digital-product",
        "career_slug": "frontend-engineer",
        "title": "Frontend Developer Intern (Sample)",
        "listing_type": "internship",
        "role_category": "Software Engineering",
        "location": "Remote",
        "work_mode": "Remote",
        "experience_level": "Entry Level",
        "min_cgpa": "6.50",
        "salary_min": 25000,
        "salary_max": 40000,
        "currency": "INR",
        "description": "Sample internship listing: build clean, accessible React + TypeScript interfaces and integrate REST APIs.",
        "required_skills": ["JavaScript", "TypeScript", "React", "HTML", "CSS", "Git"],
        "preferred_skills": ["REST APIs", "Tailwind CSS", "UI/UX Design", "Vite"],
        "eligibility": "Any degree with strong frontend portfolio projects",
        "days_until_deadline": 25,
    },
    {
        "slug": "sample-cloud-devops-jr",
        "company_slug": "acme-cloud-systems",
        "career_slug": "cloud-devops-engineer",
        "title": "Junior Cloud & DevOps Engineer (Sample)",
        "listing_type": "full_time",
        "role_category": "Cloud & Infrastructure",
        "location": "Pune",
        "work_mode": "Hybrid",
        "experience_level": "Entry to Mid",
        "min_cgpa": "7.00",
        "salary_min": 800000,
        "salary_max": 1200000,
        "currency": "INR",
        "description": "Sample full-time role: manage Docker containers, Linux hosts, CI/CD pipelines, and cloud deployments.",
        "required_skills": ["Linux", "Docker", "CI/CD", "Git", "AWS", "Bash"],
        "preferred_skills": ["Kubernetes", "Terraform", "Python", "Nginx"],
        "eligibility": "CS/IT/ECE or hands-on Linux & containerization experience",
        "days_until_deadline": 35,
    },
]

TECH_ASSESSMENTS_DATA = [
    {
        "slug": "dsa-fundamentals-check",
        "title": "DSA & Programming Fundamentals Test",
        "category": "dsa",
        "difficulty": "intermediate",
        "duration_minutes": 20,
        "description": "Timed screening covering time complexity, hash tables, stacks/queues, and core problem-solving.",
        "questions": [
            {
                "id": "dsa-1",
                "type": "mcq",
                "prompt": "What is the average-case lookup time complexity of a hash table?",
                "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
                "correct_answer": "O(1)",
                "points": 1,
                "explanation": "A well-sized hash table maps keys directly to buckets in constant O(1) average time.",
            },
            {
                "id": "dsa-2",
                "type": "mcq",
                "prompt": "Which data structure uses LIFO (Last-In, First-Out) ordering?",
                "options": ["Queue", "Stack", "Heap", "Graph"],
                "correct_answer": "Stack",
                "points": 1,
                "explanation": "Stacks push and pop from the same end, enforcing LIFO order.",
            },
            {
                "id": "dsa-3",
                "type": "mcq",
                "prompt": "Binary search requires the input array to be:",
                "options": ["Unique", "Sorted", "Even length", "Allocated on heap"],
                "correct_answer": "Sorted",
                "points": 1,
                "explanation": "Binary search eliminates half the search space each step only when elements are sorted.",
            },
        ],
    },
    {
        "slug": "sql-query-screening",
        "title": "SQL & Database Screening",
        "category": "sql",
        "difficulty": "beginner",
        "duration_minutes": 15,
        "description": "Evaluate practical SQL reasoning including JOINs, filtering aggregates, and normalization.",
        "questions": [
            {
                "id": "sql-1",
                "type": "mcq",
                "prompt": "Which clause filters rows AFTER a GROUP BY aggregation is computed?",
                "options": ["WHERE", "HAVING", "ORDER BY", "DISTINCT"],
                "correct_answer": "HAVING",
                "points": 1,
                "explanation": "WHERE filters rows before grouping; HAVING filters aggregated groups.",
            },
            {
                "id": "sql-2",
                "type": "mcq",
                "prompt": "Which JOIN returns all rows from the left table and matching rows from the right table?",
                "options": ["INNER JOIN", "LEFT JOIN", "RIGHT JOIN", "CROSS JOIN"],
                "correct_answer": "LEFT JOIN",
                "points": 1,
                "explanation": "LEFT JOIN preserves every row from the left table, filling NULLs when no match exists on the right.",
            },
            {
                "id": "sql-3",
                "type": "coding_manual",
                "prompt": "Write a SQL query returning the top 5 users by total XP from table user_xp_transactions(user_id, xp_amount).",
                "options": [],
                "correct_answer": None,
                "points": 1,
                "explanation": "Manual coding submission recorded (no untrusted code is executed on the server). Reference pattern: SELECT user_id, SUM(xp_amount) AS total_xp FROM user_xp_transactions GROUP BY user_id ORDER BY total_xp DESC LIMIT 5;",
            },
        ],
    },
]


def seed_placement(db: Session) -> dict[str, int]:
    stats = {"companies": 0, "jobs": 0, "assessments": 0}
    company_map: dict[str, CompanyProfile] = {}

    for cdata in COMPANIES_DATA:
        c = db.execute(select(CompanyProfile).where(CompanyProfile.slug == cdata["slug"])).scalar_one_or_none()
        if c is None:
            c = CompanyProfile(
                slug=cdata["slug"],
                name=cdata["name"],
                industry=cdata["industry"],
                description=cdata["description"],
                source_type=cdata["source_type"],
                interview_rounds=cdata["interview_rounds"],
                technical_topics=cdata["technical_topics"],
                hr_questions=cdata["hr_questions"],
                assessment_tips=cdata["assessment_tips"],
                last_verified_at=None,
            )
            db.add(c)
            db.flush()
            stats["companies"] += 1
        company_map[cdata["slug"]] = c

    today = date.today()
    for jdata in JOBS_DATA:
        existing = db.execute(select(JobListing).where(JobListing.slug == jdata["slug"])).scalar_one_or_none()
        if existing is None:
            comp = company_map.get(jdata["company_slug"])
            career = db.execute(select(Career).where(Career.slug == jdata["career_slug"])).scalar_one_or_none()
            db.add(
                JobListing(
                    slug=jdata["slug"],
                    company_id=comp.id if comp else None,
                    career_id=career.id if career else None,
                    title=jdata["title"],
                    company_name=comp.name if comp else "Sample Employer",
                    listing_type=jdata["listing_type"],
                    role_category=jdata["role_category"],
                    location=jdata["location"],
                    work_mode=jdata["work_mode"],
                    experience_level=jdata["experience_level"],
                    min_cgpa=Decimal(jdata["min_cgpa"]) if jdata.get("min_cgpa") else None,
                    salary_min=jdata.get("salary_min"),
                    salary_max=jdata.get("salary_max"),
                    currency=jdata.get("currency", "INR"),
                    description=jdata["description"],
                    required_skills=jdata["required_skills"],
                    preferred_skills=jdata["preferred_skills"],
                    eligibility=jdata.get("eligibility"),
                    application_deadline=today + timedelta(days=jdata.get("days_until_deadline", 30)),
                    apply_url=None,  # No fabricated external URLs
                    source_type="sample",
                    source_label="NEUROPATH Sample Listing (Demo)",
                    last_verified_at=datetime.now(timezone.utc),
                )
            )
            stats["jobs"] += 1

    for adata in TECH_ASSESSMENTS_DATA:
        existing_a = db.execute(
            select(TechAssessment).where(TechAssessment.slug == adata["slug"])
        ).scalar_one_or_none()
        if existing_a is None:
            db.add(
                TechAssessment(
                    slug=adata["slug"],
                    title=adata["title"],
                    category=adata["category"],
                    difficulty=adata["difficulty"],
                    duration_minutes=adata["duration_minutes"],
                    description=adata["description"],
                    questions=adata["questions"],
                )
            )
            stats["assessments"] += 1

    db.commit()
    return stats


if __name__ == "__main__":
    with SessionLocal() as session:
        print("Placement seed complete:", seed_placement(session))
