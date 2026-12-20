"""Idempotent seed script for NEUROPATH Phase 5 LMS catalog, quizzes, projects, and achievements.

Note: External reference links point strictly to official documentation portals.
No fabricated third-party course URLs or fake certification claims are included.
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.career import Career
from app.models.lms import (
    AchievementDefinition,
    Course,
    CourseModule,
    Lesson,
    ProjectAssignment,
    Quiz,
    QuizOption,
    QuizQuestion,
)
from app.models.skill import Skill

COURSES_DATA = [
    {
        "slug": "python-backend-fastapi",
        "title": "Modern Backend APIs with Python & FastAPI",
        "category": "Software Engineering",
        "difficulty": "intermediate",
        "career_slug": "backend-engineer",
        "description": "Build structured, validated, database-backed REST APIs with FastAPI, Pydantic, and SQLAlchemy.",
        "learning_objectives": [
            "Design clean REST endpoints with strict Pydantic schemas.",
            "Integrate relational databases using SQLAlchemy sessions.",
            "Apply authentication, error handling, and automated testing patterns.",
        ],
        "prerequisites": ["Python fundamentals", "Basic HTTP concepts"],
        "skill_tags": ["Python", "FastAPI", "REST APIs", "SQLAlchemy"],
        "estimated_hours": 10,
        "modules": [
            {
                "title": "API Foundations & Request Validation",
                "description": "Structure routers, path/query parameters, and typed schemas.",
                "lessons": [
                    {
                        "title": "Designing Predictable REST Resources",
                        "skill": "REST APIs",
                        "minutes": 25,
                        "xp": 30,
                        "content": (
                            "Predictable REST APIs organize endpoints around nouns (resources) such as "
                            "`/api/courses` or `/api/users/{id}`, and rely on HTTP methods (`GET`, `POST`, "
                            "`PATCH`, `DELETE`) and status codes (`200`, `201`, `400`, `401`, `404`, `409`, `422`) "
                            "to convey intent and outcome."
                        ),
                        "code": (
                            "from fastapi import APIRouter, HTTPException, status\n"
                            "from pydantic import BaseModel, Field\n\n"
                            "router = APIRouter(prefix='/api/items')\n\n"
                            "class ItemCreate(BaseModel):\n"
                            "    name: str = Field(min_length=2, max_length=120)\n\n"
                            "@router.post('', status_code=status.HTTP_201_CREATED)\n"
                            "def create_item(payload: ItemCreate):\n"
                            "    return {'name': payload.name}"
                        ),
                        "exercise": "Define a `POST /api/notes` endpoint with title validation (min 3 chars) and a `404` handler for missing IDs.",
                        "refs": [{"label": "FastAPI Official Docs", "url": "https://fastapi.tiangolo.com/"}],
                    },
                    {
                        "title": "Dependency Injection & Session Lifecycle",
                        "skill": "FastAPI",
                        "minutes": 30,
                        "xp": 35,
                        "content": (
                            "FastAPI's `Depends()` system lets you inject database sessions, configuration, "
                            "and authenticated users cleanly. Using a generator dependency with `try / yield / finally` "
                            "guarantees every PostgreSQL connection is returned to the pool even if an exception occurs."
                        ),
                        "code": (
                            "def get_db():\n"
                            "    db = SessionLocal()\n"
                            "    try:\n"
                            "        yield db\n"
                            "    finally:\n"
                            "        db.close()"
                        ),
                        "exercise": "Write a reusable `get_current_user` dependency that rejects missing Bearer tokens with HTTP 401.",
                        "refs": [{"label": "SQLAlchemy 2.0 Docs", "url": "https://docs.sqlalchemy.org/en/20/"}],
                    },
                ],
            },
            {
                "title": "Testing & Production Readiness",
                "description": "Protect APIs with automated tests and structured error handling.",
                "lessons": [
                    {
                        "title": "Testing FastAPI Endpoints with Pytest",
                        "skill": "Pytest",
                        "minutes": 25,
                        "xp": 35,
                        "content": (
                            "Automated tests catch regressions early when schemas or permissions change. "
                            "Always test happy paths, invalid payloads (`422`), unauthenticated requests (`401`), "
                            "and cross-user isolation (`404`)."
                        ),
                        "code": (
                            "def test_unauthenticated_returns_401(client):\n"
                            "    response = client.get('/api/profile')\n"
                            "    assert response.status_code == 401"
                        ),
                        "exercise": "Write 3 pytest cases covering 201 creation, 409 duplicate handling, and 401 unauthenticated access.",
                        "refs": [{"label": "Pytest Documentation", "url": "https://docs.pytest.org/"}],
                    },
                ],
            },
        ],
    },
    {
        "slug": "postgresql-sql-mastery",
        "title": "Relational Databases & PostgreSQL Mastery",
        "category": "Databases",
        "difficulty": "beginner",
        "career_slug": "backend-engineer",
        "description": "Learn relational modeling, constraints, indexing, joins, and query optimization in PostgreSQL.",
        "learning_objectives": [
            "Model normalized schemas with foreign keys and unique constraints.",
            "Write complex JOINs, aggregations, and CTEs.",
            "Inspect query execution plans using EXPLAIN ANALYZE.",
        ],
        "prerequisites": ["Basic programming logic"],
        "skill_tags": ["SQL", "PostgreSQL"],
        "estimated_hours": 8,
        "modules": [
            {
                "title": "Core Relational Modeling",
                "description": "Build durable schemas that enforce data integrity at the database layer.",
                "lessons": [
                    {
                        "title": "Constraints, Foreign Keys & Normalization",
                        "skill": "PostgreSQL",
                        "minutes": 25,
                        "xp": 30,
                        "content": (
                            "Application validation is essential, but database constraints (`UNIQUE`, `CHECK`, "
                            "`NOT NULL`, `FOREIGN KEY`) are the final guarantee against corrupted or duplicated state "
                            "under concurrent requests."
                        ),
                        "code": (
                            "CREATE TABLE course_enrollments (\n"
                            "  id UUID PRIMARY KEY,\n"
                            "  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,\n"
                            "  course_id UUID NOT NULL REFERENCES courses(id) ON DELETE CASCADE,\n"
                            "  UNIQUE (user_id, course_id)\n"
                            ");"
                        ),
                        "exercise": "Design a normalized schema linking `students`, `courses`, and `enrollments` with cascade deletion.",
                        "refs": [{"label": "PostgreSQL Documentation", "url": "https://www.postgresql.org/docs/"}],
                    },
                    {
                        "title": "Indexes & Query Performance Basics",
                        "skill": "SQL",
                        "minutes": 30,
                        "xp": 35,
                        "content": (
                            "Indexes accelerate `WHERE`, `JOIN`, and `ORDER BY` clauses at the cost of extra write "
                            "overhead. Index foreign keys and high-selectivity filter columns, and verify usage with `EXPLAIN ANALYZE`."
                        ),
                        "code": (
                            "EXPLAIN ANALYZE\n"
                            "SELECT title FROM courses\n"
                            "WHERE category = 'Databases' AND difficulty = 'beginner';"
                        ),
                        "exercise": "Run `EXPLAIN ANALYZE` on a filtered query before and after adding a B-tree index.",
                        "refs": [{"label": "PostgreSQL Indexes Docs", "url": "https://www.postgresql.org/docs/current/indexes.html"}],
                    },
                ],
            },
        ],
    },
    {
        "slug": "docker-cloud-devops-essentials",
        "title": "Docker, Linux & CI/CD Foundations",
        "category": "Cloud & Infrastructure",
        "difficulty": "intermediate",
        "career_slug": "cloud-devops-engineer",
        "description": "Containerize services, automate deployments with CI/CD, and operate Linux environments reliably.",
        "learning_objectives": [
            "Write clean, multi-stage Dockerfiles and Compose manifests.",
            "Manage environment variables and health checks safely.",
            "Design repeatable CI/CD build and test pipelines.",
        ],
        "prerequisites": ["Basic command line usage", "Git fundamentals"],
        "skill_tags": ["Docker", "Linux", "CI/CD", "Bash"],
        "estimated_hours": 9,
        "modules": [
            {
                "title": "Containerization Fundamentals",
                "description": "Package applications consistently across development and deployment.",
                "lessons": [
                    {
                        "title": "Writing Lean Dockerfiles & Healthchecks",
                        "skill": "Docker",
                        "minutes": 25,
                        "xp": 30,
                        "content": (
                            "Order Dockerfile instructions from least-frequently changed (system packages, dependency locks) "
                            "to most-frequently changed (application source) to maximize layer caching. "
                            "Always define a `healthcheck` for database services."
                        ),
                        "code": (
                            "FROM python:3.13-slim\n"
                            "WORKDIR /app\n"
                            "COPY requirements.txt .\n"
                            "RUN pip install --no-cache-dir -r requirements.txt\n"
                            "COPY app ./app\n"
                            "CMD [\"uvicorn\", \"app.main:app\", \"--host\", \"0.0.0.0\"]"
                        ),
                        "exercise": "Create a `docker-compose.yml` running a database service with a named volume and `pg_isready` healthcheck.",
                        "refs": [{"label": "Docker Documentation", "url": "https://docs.docker.com/"}],
                    },
                    {
                        "title": "CI/CD Pipelines & Automated Quality Gates",
                        "skill": "CI/CD",
                        "minutes": 25,
                        "xp": 35,
                        "content": (
                            "A reliable CI pipeline runs linting, type checks, automated tests, and production builds "
                            "on every pull request before any change reaches deployment."
                        ),
                        "code": (
                            "name: CI\n"
                            "on: [push, pull_request]\n"
                            "jobs:\n"
                            "  test:\n"
                            "    runs-on: ubuntu-latest\n"
                            "    steps:\n"
                            "      - uses: actions/checkout@v4\n"
                            "      - run: npm run build"
                        ),
                        "exercise": "Draft a workflow that runs backend pytest and frontend TypeScript checks on push.",
                        "refs": [{"label": "GitHub Actions Docs", "url": "https://docs.github.com/en/actions"}],
                    },
                ],
            },
        ],
    },
    {
        "slug": "applied-data-science-python",
        "title": "Applied Data Science with Python & scikit-learn",
        "category": "Data & AI",
        "difficulty": "intermediate",
        "career_slug": "data-scientist",
        "description": "Clean datasets, engineer features, evaluate machine learning models, and communicate findings clearly.",
        "learning_objectives": [
            "Transform tabular data with Pandas and NumPy.",
            "Train and validate supervised models using scikit-learn.",
            "Prevent data leakage with proper train/test splits.",
        ],
        "prerequisites": ["Python basics", "Introductory statistics"],
        "skill_tags": ["Python", "Pandas", "NumPy", "scikit-learn", "Machine Learning", "Statistics"],
        "estimated_hours": 12,
        "modules": [
            {
                "title": "Exploratory Analysis & Modeling",
                "description": "From raw CSVs to validated predictive pipelines.",
                "lessons": [
                    {
                        "title": "Preventing Leakage with scikit-learn Pipelines",
                        "skill": "scikit-learn",
                        "minutes": 30,
                        "xp": 35,
                        "content": (
                            "Fitting scalers or imputers on the entire dataset before splitting leaks test-set statistics "
                            "into training. Wrap preprocessing and estimators inside a `Pipeline` so transformations "
                            "fit strictly on training folds."
                        ),
                        "code": (
                            "from sklearn.pipeline import make_pipeline\n"
                            "from sklearn.preprocessing import StandardScaler\n"
                            "from sklearn.linear_model import LogisticRegression\n\n"
                            "model = make_pipeline(StandardScaler(), LogisticRegression())\n"
                            "model.fit(X_train, y_train)"
                        ),
                        "exercise": "Compare a baseline dummy classifier against a regularized logistic regression pipeline using F1-score.",
                        "refs": [{"label": "scikit-learn User Guide", "url": "https://scikit-learn.org/stable/user_guide.html"}],
                    },
                ],
            },
        ],
    },
    {
        "slug": "modern-react-typescript",
        "title": "Production Frontend with React & TypeScript",
        "category": "Software Engineering",
        "difficulty": "beginner",
        "career_slug": "frontend-engineer",
        "description": "Build type-safe, accessible, maintainable web interfaces using React 19, TypeScript, and Vite.",
        "learning_objectives": [
            "Author reusable typed React components and custom hooks.",
            "Manage loading, error, and empty UI states cleanly.",
            "Integrate frontend applications with authenticated REST APIs.",
        ],
        "prerequisites": ["HTML, CSS & JavaScript fundamentals"],
        "skill_tags": ["React", "TypeScript", "JavaScript", "HTML", "CSS"],
        "estimated_hours": 9,
        "modules": [
            {
                "title": "Typed Components & State",
                "description": "Write resilient UI code caught at compile time.",
                "lessons": [
                    {
                        "title": "Designing Discriminated Props & Async States",
                        "skill": "TypeScript",
                        "minutes": 25,
                        "xp": 30,
                        "content": (
                            "Explicit loading, error, and success states prevent impossible UI combinations. "
                            "Type API responses strictly so backend contract mismatches surface during `tsc` builds."
                        ),
                        "code": (
                            "interface LoadState<T> {\n"
                            "  status: 'loading' | 'error' | 'ready';\n"
                            "  data?: T;\n"
                            "  error?: string;\n"
                            "}"
                        ),
                        "exercise": "Build a reusable `StatusBanner` component supporting `success` and `error` variants with proper ARIA roles.",
                        "refs": [{"label": "React Official Docs", "url": "https://react.dev/"}],
                    },
                ],
            },
        ],
    },
]

QUIZZES_DATA = [
    {
        "slug": "backend-rest-fastapi-quiz",
        "title": "Backend APIs & FastAPI Assessment",
        "description": "Verify your understanding of REST status codes, validation, authentication, and safe DB session handling.",
        "course_slug": "python-backend-fastapi",
        "skill": "FastAPI",
        "difficulty": "intermediate",
        "passing_score": 70,
        "xp_reward": 80,
        "target_proficiency_level": 4,
        "questions": [
            {
                "type": "single_choice",
                "prompt": "Which HTTP status code is most appropriate when creating a new resource via POST?",
                "explanation": "201 Created indicates that the request succeeded and a new resource was persisted.",
                "options": [
                    ("200 OK", False),
                    ("201 Created", True),
                    ("204 No Content", False),
                    ("409 Conflict", False),
                ],
            },
            {
                "type": "multiple_choice",
                "prompt": "Select all practices that protect authenticated FastAPI endpoints.",
                "explanation": "Validating JWT signatures/expiry and scoping queries by current_user.id prevent unauthorized access and IDOR.",
                "options": [
                    ("Verify JWT signature and expiry on every protected request", True),
                    ("Scope every database query by authenticated user_id", True),
                    ("Trust user_id passed in the request body instead of the token", False),
                    ("Return HTTP 401 when no valid token is provided", True),
                ],
            },
            {
                "type": "true_false",
                "prompt": "True or False: Using try/yield/finally in a FastAPI DB dependency ensures sessions close even when an endpoint raises an exception.",
                "explanation": "True — Python executes the finally block after FastAPI finishes handling the request or exception.",
                "options": [
                    ("True", True),
                    ("False", False),
                ],
            },
            {
                "type": "single_choice",
                "prompt": "Which HTTP status code should be returned when a user tries to register with an already-existing email address?",
                "explanation": "409 Conflict signals that the request conflicts with the current state of the resource (duplicate unique key).",
                "options": [
                    ("401 Unauthorized", False),
                    ("404 Not Found", False),
                    ("409 Conflict", True),
                    ("500 Internal Server Error", False),
                ],
            },
        ],
    },
    {
        "slug": "postgresql-sql-fundamentals-quiz",
        "title": "PostgreSQL & SQL Integrity Quiz",
        "description": "Test your grasp of constraints, indexes, and relational design.",
        "course_slug": "postgresql-sql-mastery",
        "skill": "PostgreSQL",
        "difficulty": "beginner",
        "passing_score": 70,
        "xp_reward": 75,
        "target_proficiency_level": 3,
        "questions": [
            {
                "type": "single_choice",
                "prompt": "Which constraint prevents a user from enrolling in the same course twice at the database level?",
                "explanation": "A composite UNIQUE constraint on (user_id, course_id) guarantees uniqueness even under race conditions.",
                "options": [
                    ("UNIQUE (user_id, course_id)", True),
                    ("CHECK (course_id IS NOT NULL)", False),
                    ("DEFAULT 'enrolled'", False),
                    ("ORDER BY course_id", False),
                ],
            },
            {
                "type": "true_false",
                "prompt": "True or False: Adding an index to every column always makes both reads and writes faster.",
                "explanation": "False — indexes speed up reads on filtered/joined columns but add overhead to INSERT, UPDATE, and DELETE operations.",
                "options": [
                    ("True", False),
                    ("False", True),
                ],
            },
            {
                "type": "single_choice",
                "prompt": "Which PostgreSQL command displays actual execution timings and scan types for a query?",
                "explanation": "EXPLAIN ANALYZE executes the query and reports real timing, row counts, and plan nodes.",
                "options": [
                    ("SHOW TABLES", False),
                    ("EXPLAIN ANALYZE", True),
                    ("VACUUM FULL", False),
                    ("ANALYZE SCHEMA", False),
                ],
            },
        ],
    },
    {
        "slug": "docker-devops-quiz",
        "title": "Docker & CI/CD Assessment",
        "description": "Assess your understanding of container layering, health checks, and CI quality gates.",
        "course_slug": "docker-cloud-devops-essentials",
        "skill": "Docker",
        "difficulty": "intermediate",
        "passing_score": 70,
        "xp_reward": 80,
        "target_proficiency_level": 3,
        "questions": [
            {
                "type": "single_choice",
                "prompt": "Why should `COPY requirements.txt .` and `pip install` appear before `COPY . .` in a Dockerfile?",
                "explanation": "Placing stable dependency layers first allows Docker to reuse cached layers when only application code changes.",
                "options": [
                    ("To optimize Docker build layer caching", True),
                    ("Because Python cannot read files after COPY . .", False),
                    ("To disable container networking", False),
                ],
            },
            {
                "type": "multiple_choice",
                "prompt": "Select all checks that belong in a standard CI pipeline.",
                "explanation": "Type checking, automated tests, and production builds catch regressions before deployment.",
                "options": [
                    ("TypeScript / static type checking", True),
                    ("Automated unit and API tests", True),
                    ("Hardcoding production secrets in the repo", False),
                    ("Production build verification", True),
                ],
            },
        ],
    },
]

PROJECTS_DATA = [
    {
        "slug": "task-api-auth-service",
        "career_slug": "backend-engineer",
        "title": "Production Task Management REST API",
        "difficulty": "intermediate",
        "description": "Design and build a secure multi-user task API with FastAPI, PostgreSQL, Alembic migrations, and automated pytest coverage.",
        "objectives": [
            "Implement JWT authentication with password hashing.",
            "Enforce per-user ownership isolation on all CRUD routes.",
            "Add Alembic migrations and Docker Compose setup.",
        ],
        "required_skills": ["Python", "FastAPI", "PostgreSQL", "SQL", "Docker", "Pytest"],
        "milestones": [
            "Design normalized PostgreSQL schema and initial migration",
            "Implement register/login/logout endpoints",
            "Implement user-scoped task CRUD with validation",
            "Write automated tests for auth and isolation",
        ],
        "estimated_hours": 14,
        "xp_reward": 180,
    },
    {
        "slug": "churn-ml-pipeline",
        "career_slug": "data-scientist",
        "title": "End-to-End Customer Churn Prediction Pipeline",
        "difficulty": "intermediate",
        "career_slug": "data-scientist",
        "description": "Build a reproducible tabular ML workflow with exploratory analysis, leak-free scikit-learn pipelines, and clear model evaluation.",
        "objectives": [
            "Perform EDA documenting class imbalance and missing values.",
            "Build a preprocessing + classifier pipeline with cross-validation.",
            "Interpret feature importance and precision/recall trade-offs.",
        ],
        "required_skills": ["Python", "Pandas", "NumPy", "scikit-learn", "Statistics", "Machine Learning"],
        "milestones": [
            "Clean dataset and document exploratory insights",
            "Train baseline and tuned models inside a Pipeline",
            "Evaluate ROC-AUC, precision, recall, and confusion matrix",
            "Summarize recommendations in a concise technical report",
        ],
        "estimated_hours": 16,
        "xp_reward": 200,
    },
    {
        "slug": "containerized-ci-stack",
        "career_slug": "cloud-devops-engineer",
        "title": "Containerized Full-Stack CI/CD Deployment",
        "difficulty": "advanced",
        "description": "Dockerize a frontend + API + PostgreSQL stack with health checks, environment templates, and automated CI pipelines.",
        "objectives": [
            "Write lean multi-stage Dockerfiles for backend and frontend.",
            "Configure Docker Compose with volumes and readiness checks.",
            "Create a CI workflow validating tests and production builds.",
        ],
        "required_skills": ["Docker", "Linux", "CI/CD", "Bash", "PostgreSQL"],
        "milestones": [
            "Containerize API and frontend services",
            "Add healthchecks and persistent database volumes",
            "Configure automated CI build and test workflow",
            "Document deployment and rollback procedures",
        ],
        "estimated_hours": 18,
        "xp_reward": 220,
    },
    {
        "slug": "accessible-portfolio-dashboard",
        "career_slug": "frontend-engineer",
        "title": "Responsive Analytics Dashboard in React & TypeScript",
        "difficulty": "beginner",
        "description": "Build an accessible, responsive multi-view dashboard consuming real REST endpoints with strict TypeScript types.",
        "objectives": [
            "Build reusable card, filter, and modal components.",
            "Handle loading, empty, and error states cleanly.",
            "Verify responsive layout across mobile and desktop viewports.",
        ],
        "required_skills": ["React", "TypeScript", "JavaScript", "HTML", "CSS"],
        "milestones": [
            "Define design tokens and responsive shell layout",
            "Implement typed API client and state hooks",
            "Build filterable data views and detail cards",
            "Audit keyboard navigation and color contrast",
        ],
        "estimated_hours": 12,
        "xp_reward": 150,
    },
]

ACHIEVEMENTS_DATA = [
    ("first_enrollment", "Path Starter", "Enrolled in your first NEUROPATH learning course.", "milestone", 25),
    ("first_lesson", "Momentum Builder", "Completed your first lesson.", "progress", 30),
    ("five_lessons", "Consistent Learner", "Completed 5 lessons across your courses.", "progress", 60),
    ("first_course_complete", "Course Finisher", "Completed 100% of a course.", "milestone", 100),
    ("first_quiz_pass", "Verified Knowledge", "Passed your first skill assessment quiz.", "assessment", 75),
    ("first_project", "Builder Mindset", "Submitted your first practical career project.", "project", 100),
    ("first_roadmap", "Clear Direction", "Generated a personalized career learning roadmap.", "milestone", 40),
]


def seed_lms(db: Session) -> dict[str, int]:
    stats = {"courses": 0, "lessons": 0, "quizzes": 0, "projects": 0, "achievements": 0}

    def _get_career(slug: str | None) -> Career | None:
        if not slug:
            return None
        return db.execute(select(Career).where(Career.slug == slug)).scalar_one_or_none()

    def _get_skill(name: str | None) -> Skill | None:
        if not name:
            return None
        return db.execute(select(Skill).where(func.lower(Skill.name) == name.lower())).scalar_one_or_none()

    course_by_slug: dict[str, Course] = {}
    for cdata in COURSES_DATA:
        course = db.execute(select(Course).where(Course.slug == cdata["slug"])).scalar_one_or_none()
        if course is None:
            career = _get_career(cdata.get("career_slug"))
            course = Course(
                slug=cdata["slug"],
                title=cdata["title"],
                category=cdata["category"],
                difficulty=cdata["difficulty"],
                description=cdata["description"],
                learning_objectives=cdata["learning_objectives"],
                prerequisites=cdata["prerequisites"],
                skill_tags=cdata["skill_tags"],
                estimated_hours=cdata["estimated_hours"],
                career_id=career.id if career else None,
            )
            db.add(course)
            db.flush()
            stats["courses"] += 1

            for m_idx, mdata in enumerate(cdata["modules"], start=1):
                mod = CourseModule(
                    course_id=course.id,
                    module_order=m_idx,
                    title=mdata["title"],
                    description=mdata.get("description"),
                )
                db.add(mod)
                db.flush()

                for l_idx, ldata in enumerate(mdata["lessons"], start=1):
                    skill = _get_skill(ldata.get("skill"))
                    lesson = Lesson(
                        module_id=mod.id,
                        skill_id=skill.id if skill else None,
                        lesson_order=l_idx,
                        title=ldata["title"],
                        content_type="text",
                        content_markdown=ldata["content"],
                        code_example=ldata.get("code"),
                        practical_exercise=ldata.get("exercise"),
                        reference_links=ldata.get("refs", []),
                        estimated_minutes=ldata.get("minutes", 20),
                        xp_reward=ldata.get("xp", 25),
                    )
                    db.add(lesson)
                    stats["lessons"] += 1

        course_by_slug[cdata["slug"]] = course

    for qdata in QUIZZES_DATA:
        existing_q = db.execute(select(Quiz).where(Quiz.slug == qdata["slug"])).scalar_one_or_none()
        if existing_q is None:
            course = course_by_slug.get(qdata["course_slug"])
            skill = _get_skill(qdata.get("skill"))
            quiz = Quiz(
                slug=qdata["slug"],
                title=qdata["title"],
                description=qdata.get("description"),
                course_id=course.id if course else None,
                skill_id=skill.id if skill else None,
                difficulty=qdata["difficulty"],
                passing_score=qdata["passing_score"],
                xp_reward=qdata["xp_reward"],
                target_proficiency_level=qdata["target_proficiency_level"],
            )
            db.add(quiz)
            db.flush()
            stats["quizzes"] += 1

            for q_idx, question_data in enumerate(qdata["questions"], start=1):
                q = QuizQuestion(
                    quiz_id=quiz.id,
                    question_order=q_idx,
                    question_type=question_data["type"],
                    prompt=question_data["prompt"],
                    explanation=question_data["explanation"],
                    points=1,
                )
                db.add(q)
                db.flush()
                for o_idx, (opt_text, is_corr) in enumerate(question_data["options"], start=1):
                    db.add(
                        QuizOption(
                            question_id=q.id,
                            option_order=o_idx,
                            option_text=opt_text,
                            is_correct=is_corr,
                        )
                    )

    for pdata in PROJECTS_DATA:
        existing_p = db.execute(
            select(ProjectAssignment).where(ProjectAssignment.slug == pdata["slug"])
        ).scalar_one_or_none()
        if existing_p is None:
            career = _get_career(pdata.get("career_slug"))
            db.add(
                ProjectAssignment(
                    slug=pdata["slug"],
                    career_id=career.id if career else None,
                    title=pdata["title"],
                    difficulty=pdata["difficulty"],
                    description=pdata["description"],
                    objectives=pdata["objectives"],
                    required_skills=pdata["required_skills"],
                    milestones=pdata["milestones"],
                    estimated_hours=pdata["estimated_hours"],
                    xp_reward=pdata["xp_reward"],
                )
            )
            stats["projects"] += 1

    for code, title, desc, cat, xp_bonus in ACHIEVEMENTS_DATA:
        existing_a = db.execute(
            select(AchievementDefinition).where(AchievementDefinition.code == code)
        ).scalar_one_or_none()
        if existing_a is None:
            db.add(
                AchievementDefinition(
                    code=code,
                    title=title,
                    description=desc,
                    category=cat,
                    xp_bonus=xp_bonus,
                )
            )
            stats["achievements"] += 1

    db.commit()
    return stats


if __name__ == "__main__":
    with SessionLocal() as session:
        print("LMS seed complete:", seed_lms(session))
