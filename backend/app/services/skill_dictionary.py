"""Structured skill dictionary and normalization helpers for NEUROPATH."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SkillEntry:
    canonical: str
    category: str
    aliases: tuple[str, ...]


# Structured technical skill dictionary: Programming Languages, Frameworks, Databases, Cloud/Tools
TECHNICAL_SKILL_DICTIONARY: tuple[SkillEntry, ...] = (
    # Programming Languages
    SkillEntry("Python", "Programming Languages", ("python", "python3", "py")),
    SkillEntry("JavaScript", "Programming Languages", ("javascript", "js", "ecmascript", "es6")),
    SkillEntry("TypeScript", "Programming Languages", ("typescript", "ts")),
    SkillEntry("Java", "Programming Languages", ("java", "core java", "java 17", "java 21")),
    SkillEntry("C++", "Programming Languages", ("c++", "cpp")),
    SkillEntry("C", "Programming Languages", ("c language", "ansi c")),
    SkillEntry("C#", "Programming Languages", ("c#", "csharp", "c-sharp")),
    SkillEntry("Go", "Programming Languages", ("golang", "go language")),
    SkillEntry("Rust", "Programming Languages", ("rust", "rustlang")),
    SkillEntry("SQL", "Programming Languages", ("sql", "structured query language", "pl/sql", "t-sql")),
    SkillEntry("R", "Programming Languages", ("r language", "r programming", "rstudio")),
    SkillEntry("Kotlin", "Programming Languages", ("kotlin",)),
    SkillEntry("Swift", "Programming Languages", ("swift",)),
    SkillEntry("PHP", "Programming Languages", ("php",)),
    SkillEntry("Ruby", "Programming Languages", ("ruby",)),
    SkillEntry("Scala", "Programming Languages", ("scala",)),
    SkillEntry("MATLAB", "Programming Languages", ("matlab",)),
    SkillEntry("HTML", "Programming Languages", ("html", "html5")),
    SkillEntry("CSS", "Programming Languages", ("css", "css3", "scss", "sass")),
    SkillEntry("Bash", "Programming Languages", ("bash", "shell scripting", "shell script")),

    # Frameworks & Libraries
    SkillEntry("React", "Frameworks & Libraries", ("react", "react.js", "reactjs")),
    SkillEntry("Next.js", "Frameworks & Libraries", ("next.js", "nextjs")),
    SkillEntry("Angular", "Frameworks & Libraries", ("angular", "angularjs")),
    SkillEntry("Vue.js", "Frameworks & Libraries", ("vue", "vue.js", "vuejs")),
    SkillEntry("Node.js", "Frameworks & Libraries", ("node.js", "nodejs", "node")),
    SkillEntry("Express.js", "Frameworks & Libraries", ("express.js", "expressjs", "express")),
    SkillEntry("FastAPI", "Frameworks & Libraries", ("fastapi", "fast api")),
    SkillEntry("Django", "Frameworks & Libraries", ("django", "django rest framework", "drf")),
    SkillEntry("Flask", "Frameworks & Libraries", ("flask",)),
    SkillEntry("Spring Boot", "Frameworks & Libraries", ("spring boot", "springboot", "spring framework")),
    SkillEntry("ASP.NET Core", "Frameworks & Libraries", ("asp.net", "asp.net core", ".net core", "dotnet")),
    SkillEntry("SQLAlchemy", "Frameworks & Libraries", ("sqlalchemy",)),
    SkillEntry("Tailwind CSS", "Frameworks & Libraries", ("tailwind", "tailwindcss", "tailwind css")),
    SkillEntry("Redux", "Frameworks & Libraries", ("redux", "redux toolkit")),
    SkillEntry("GraphQL", "Frameworks & Libraries", ("graphql", "apollo graphql")),
    SkillEntry("REST APIs", "Frameworks & Libraries", ("rest api", "rest apis", "restful", "restful apis", "rest")),
    SkillEntry("Flutter", "Frameworks & Libraries", ("flutter",)),
    SkillEntry("React Native", "Frameworks & Libraries", ("react native",)),
    SkillEntry("TensorFlow", "Frameworks & Libraries", ("tensorflow", "tf")),
    SkillEntry("PyTorch", "Frameworks & Libraries", ("pytorch",)),
    SkillEntry("scikit-learn", "Frameworks & Libraries", ("scikit-learn", "sklearn", "scikit learn")),
    SkillEntry("Pandas", "Frameworks & Libraries", ("pandas",)),
    SkillEntry("NumPy", "Frameworks & Libraries", ("numpy",)),
    SkillEntry("Keras", "Frameworks & Libraries", ("keras",)),
    SkillEntry("OpenCV", "Frameworks & Libraries", ("opencv",)),
    SkillEntry("LangChain", "Frameworks & Libraries", ("langchain",)),
    SkillEntry("Hugging Face", "Frameworks & Libraries", ("hugging face", "huggingface", "transformers")),
    SkillEntry("Matplotlib", "Frameworks & Libraries", ("matplotlib", "seaborn")),
    SkillEntry("Apache Spark", "Frameworks & Libraries", ("apache spark", "pyspark", "spark")),
    SkillEntry("Hadoop", "Frameworks & Libraries", ("hadoop",)),

    # Databases
    SkillEntry("PostgreSQL", "Databases", ("postgresql", "postgres", "psql")),
    SkillEntry("MySQL", "Databases", ("mysql", "mariadb")),
    SkillEntry("MongoDB", "Databases", ("mongodb", "mongo")),
    SkillEntry("Redis", "Databases", ("redis",)),
    SkillEntry("SQLite", "Databases", ("sqlite", "sqlite3")),
    SkillEntry("Oracle Database", "Databases", ("oracle db", "oracle database")),
    SkillEntry("Elasticsearch", "Databases", ("elasticsearch", "elastic search")),
    SkillEntry("DynamoDB", "Databases", ("dynamodb",)),
    SkillEntry("Firebase", "Databases", ("firebase", "firestore")),
    SkillEntry("Supabase", "Databases", ("supabase",)),
    SkillEntry("Cassandra", "Databases", ("cassandra",)),

    # Cloud, DevOps & Tools
    SkillEntry("Git", "Tools & Platforms", ("git", "github", "gitlab", "bitbucket")),
    SkillEntry("Docker", "Tools & Platforms", ("docker", "dockerfile", "docker compose")),
    SkillEntry("Kubernetes", "Tools & Platforms", ("kubernetes", "k8s")),
    SkillEntry("AWS", "Tools & Platforms", ("aws", "amazon web services", "ec2", "s3", "lambda")),
    SkillEntry("Microsoft Azure", "Tools & Platforms", ("azure", "microsoft azure")),
    SkillEntry("Google Cloud", "Tools & Platforms", ("gcp", "google cloud", "google cloud platform")),
    SkillEntry("Linux", "Tools & Platforms", ("linux", "ubuntu", "unix")),
    SkillEntry("CI/CD", "Tools & Platforms", ("ci/cd", "cicd", "github actions", "jenkins", "gitlab ci")),
    SkillEntry("Terraform", "Tools & Platforms", ("terraform", "iac")),
    SkillEntry("Nginx", "Tools & Platforms", ("nginx",)),
    SkillEntry("Apache Kafka", "Tools & Platforms", ("kafka", "apache kafka")),
    SkillEntry("Airflow", "Tools & Platforms", ("airflow", "apache airflow")),
    SkillEntry("Power BI", "Tools & Platforms", ("power bi", "powerbi")),
    SkillEntry("Tableau", "Tools & Platforms", ("tableau",)),
    SkillEntry("Excel", "Tools & Platforms", ("microsoft excel", "ms excel", "excel")),
    SkillEntry("Postman", "Tools & Platforms", ("postman",)),
    SkillEntry("Jira", "Tools & Platforms", ("jira",)),
    SkillEntry("Figma", "Tools & Platforms", ("figma",)),
    SkillEntry("Pytest", "Tools & Platforms", ("pytest", "unit testing", "unittest")),
    SkillEntry("Jest", "Tools & Platforms", ("jest", "vitest", "cypress", "playwright")),
    SkillEntry("OWASP", "Tools & Platforms", ("owasp", "penetration testing", "pentesting")),
    SkillEntry("Wireshark", "Tools & Platforms", ("wireshark", "nmap", "burp suite")),
    SkillEntry("SIEM", "Tools & Platforms", ("siem", "splunk", "qradar")),
    SkillEntry("Alembic", "Tools & Platforms", ("alembic",)),
    SkillEntry("Vite", "Tools & Platforms", ("vite", "webpack")),
    SkillEntry("JWT", "Tools & Platforms", ("jwt", "json web token", "oauth", "oauth2")),

    # Core CS & Analytics Concepts
    SkillEntry("Machine Learning", "Core Concepts", ("machine learning", "ml")),
    SkillEntry("Deep Learning", "Core Concepts", ("deep learning", "neural networks")),
    SkillEntry("NLP", "Core Concepts", ("nlp", "natural language processing")),
    SkillEntry("Computer Vision", "Core Concepts", ("computer vision",)),
    SkillEntry("Data Structures & Algorithms", "Core Concepts", ("data structures", "algorithms", "dsa")),
    SkillEntry("System Design", "Core Concepts", ("system design", "microservices", "distributed systems")),
    SkillEntry("Statistics", "Core Concepts", ("statistics", "statistical analysis", "probability")),
    SkillEntry("Data Visualization", "Core Concepts", ("data visualization", "dashboarding")),
    SkillEntry("ETL Pipelines", "Core Concepts", ("etl", "data pipeline", "data pipelines", "elt")),
    SkillEntry("Agile / Scrum", "Core Concepts", ("agile", "scrum", "kanban")),
    SkillEntry("Network Security", "Core Concepts", ("network security", "cybersecurity", "cryptography", "iam")),
    SkillEntry("Product Strategy", "Core Concepts", ("product strategy", "roadmapping", "user research", "a/b testing")),
    SkillEntry("UI/UX Design", "Core Concepts", ("ui/ux", "ux design", "ui design", "wireframing", "prototyping")),
)

SOFT_SKILL_DICTIONARY: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Communication", ("communication", "written communication", "verbal communication", "presentation")),
    ("Leadership", ("leadership", "led a team", "team lead", "mentoring", "mentored")),
    ("Teamwork", ("teamwork", "team player", "collaboration", "collaborated", "cross-functional")),
    ("Problem Solving", ("problem solving", "problem-solving", "troubleshooting", "analytical thinking")),
    ("Critical Thinking", ("critical thinking", "strategic thinking")),
    ("Time Management", ("time management", "prioritization", "deadline")),
    ("Adaptability", ("adaptability", "adaptable", "fast learner", "quick learner")),
    ("Project Management", ("project management", "stakeholder management", "coordination")),
    ("Attention to Detail", ("attention to detail", "detail-oriented")),
    ("Initiative", ("self-starter", "ownership", "proactive", "initiative")),
)

# Ambiguous short tokens requiring strict word-boundary & case-sensitive or contextual matching
_CASE_SENSITIVE_ALIASES = {"py", "js", "ts", "ml", "tf", "drf", "iac", "siem", "jwt", "dsa", "etl", "elt", "nlp"}


def _build_alias_lookup() -> dict[str, SkillEntry]:
    lookup: dict[str, SkillEntry] = {}
    for entry in TECHNICAL_SKILL_DICTIONARY:
        lookup[entry.canonical.lower()] = entry
        for alias in entry.aliases:
            lookup[alias.lower()] = entry
    return lookup


ALIAS_LOOKUP = _build_alias_lookup()


def normalize_skill_name(raw_name: str) -> tuple[str, str]:
    """Return (canonical_name, category) if known, else cleaned title/input and 'Other'."""
    cleaned = " ".join(raw_name.strip().split())
    entry = ALIAS_LOOKUP.get(cleaned.lower())
    if entry is not None:
        return entry.canonical, entry.category
    return cleaned, "Other"


def _pattern_for_alias(alias: str) -> re.Pattern[str]:
    escaped = re.escape(alias)
    # Use non-alphanumeric boundaries so tokens like "C++", "C#", "Node.js", ".NET" match accurately.
    return re.compile(rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9])", re.IGNORECASE)


def _match_single_c(text: str) -> bool:
    # Match standalone capital C in programming contexts like "C, C++", "Languages: C, Python"
    return bool(re.search(r"(?<![A-Za-z0-9+#])C(?![A-Za-z0-9+#\.])", text)) and bool(
        re.search(r"(?:C,\s*C\+\+|C/C\+\+|Languages?[^\n]{0,80}\bC\b|Skills?[^\n]{0,120}\bC\b)", text, re.IGNORECASE)
    )


def _match_single_r(text: str) -> bool:
    return bool(
        re.search(r"(?:RStudio|Languages?[^\n]{0,80}\bR\b|Python\s*(?:,|/|and)\s*R\b|\bR\s*(?:,|/|and)\s*Python\b)", text, re.IGNORECASE)
    )


def identify_technical_skills(text: str) -> list[dict[str, str]]:
    """Extract normalized, deduplicated technical skills from raw resume text."""
    found: dict[str, dict[str, str]] = {}

    for entry in TECHNICAL_SKILL_DICTIONARY:
        matched = False
        if entry.canonical == "C":
            matched = _match_single_c(text)
        elif entry.canonical == "R":
            matched = _match_single_r(text)
        else:
            for alias in entry.aliases:
                if alias in _CASE_SENSITIVE_ALIASES:
                    pattern = re.compile(rf"(?<![A-Za-z0-9]){re.escape(alias.upper())}(?![A-Za-z0-9])")
                elif alias == "node":
                    # Avoid matching generic English word "node" outside JS context
                    continue
                elif alias == "rest":
                    continue
                else:
                    pattern = _pattern_for_alias(alias)
                if pattern.search(text):
                    matched = True
                    break

        if matched:
            found[entry.canonical.lower()] = {
                "name": entry.canonical,
                "category": entry.category,
            }

    return sorted(found.values(), key=lambda s: (s["category"], s["name"]))


def identify_soft_skills(text: str) -> list[str]:
    """Extract deduplicated soft skills from resume text."""
    lowered = text.lower()
    results: list[str] = []
    for canonical, phrases in SOFT_SKILL_DICTIONARY:
        for phrase in phrases:
            if _pattern_for_alias(phrase).search(lowered):
                results.append(canonical)
                break
    return sorted(results)
