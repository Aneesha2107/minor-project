"""Canonical skill catalogue and skill-name normalisation.

A single definition per skill lives in the database. This module seeds that
catalogue and provides deterministic alias-based normalisation so that resumes
and job descriptions that say "MS Excel", "excel" or "Microsoft Excel" all map
to the same canonical skill.
"""
from __future__ import annotations

import re

CATEGORIES: dict[str, list[tuple[str, str, bool, list[str]]]] = {
    "Programming Languages": [
        ("python", "Python", True, ["py", "python3"]),
        ("java", "Java", False, []),
        ("javascript", "JavaScript", True, ["js", "es6", "ecmascript"]),
        ("typescript", "TypeScript", True, ["ts"]),
        ("c", "C", False, ["c language"]),
        ("cpp", "C++", False, ["cplusplus", "c plus plus"]),
        ("csharp", "C#", False, ["c sharp", "dotnet c#", ".net"]),
        ("php", "PHP", False, []),
        ("go", "Go", False, ["golang"]),
        ("r", "R", False, ["r language"]),
        ("sql", "SQL", True, ["ansi sql", "structured query language"]),
    ],
    "Data & Analytics": [
        ("excel", "Microsoft Excel", True, ["ms excel", "excel", "spreadsheets", "advanced excel"]),
        ("power_bi", "Power BI", True, ["powerbi", "microsoft power bi", "pbi"]),
        ("tableau", "Tableau", True, []),
        ("pandas", "Pandas", False, ["python pandas"]),
        ("numpy", "NumPy", False, ["numpy"]),
        ("data_analysis", "Data Analysis", False, ["data analytics", "analytics"]),
        ("data_visualization", "Data Visualization", False, ["visualization", "data viz"]),
        ("statistics", "Statistics", False, ["statistical analysis"]),
        ("machine_learning", "Machine Learning", False, ["ml", "scikit-learn", "sklearn"]),
        ("deep_learning", "Deep Learning", False, ["neural networks", "tensorflow", "pytorch"]),
        ("data_cleaning", "Data Cleaning", False, ["data wrangling", "data preprocessing"]),
    ],
    "Databases": [
        ("postgresql", "PostgreSQL", True, ["postgres", "psql", "postgres sql"]),
        ("mysql", "MySQL", True, ["my sql"]),
        ("sqlite", "SQLite", False, []),
        ("mongodb", "MongoDB", False, ["mongo"]),
        ("database_design", "Database Design", False, ["dbms", "database management", "normalization"]),
        ("oracle_db", "Oracle Database", False, ["oracle", "pl/sql", "plsql"]),
    ],
    "Web Development": [
        ("html", "HTML", True, ["html5"]),
        ("css", "CSS", True, ["css3", "scss", "sass"]),
        ("react", "React", True, ["reactjs", "react.js"]),
        ("nextjs", "Next.js", False, ["next js", "next"]),
        ("nodejs", "Node.js", False, ["node", "node js"]),
        ("rest_api", "REST APIs", False, ["rest", "restful", "api development", "apis"]),
        ("tailwind", "Tailwind CSS", False, ["tailwindcss"]),
        ("django", "Django", False, []),
        ("flask", "Flask", False, []),
        ("fastapi", "FastAPI", False, ["fast api"]),
        ("spring_boot", "Spring Boot", False, ["spring"]),
        ("graphql", "GraphQL", False, []),
    ],
    "Tools & Platforms": [
        ("git", "Git", False, ["github", "gitlab", "version control", "bitbucket"]),
        ("docker", "Docker", False, ["containers", "containerization"]),
        ("linux", "Linux", False, ["unix", "bash", "shell scripting"]),
        ("aws", "AWS", False, ["amazon web services", "ec2", "s3"]),
        ("azure", "Microsoft Azure", False, ["azure cloud"]),
        ("gcp", "Google Cloud", False, ["google cloud platform"]),
        ("jira", "Jira", False, ["atlassian jira"]),
        ("postman", "Postman", False, ["api testing"]),
        ("testing", "Software Testing", False, ["unit testing", "pytest", "jest", "automated testing"]),
    ],
    "Professional Skills": [
        ("communication", "Communication", False, ["verbal communication", "written communication"]),
        ("problem_solving", "Problem Solving", False, ["analytical skills"]),
        ("teamwork", "Teamwork", False, ["collaboration", "team player"]),
        ("presentation", "Presentation", False, ["public speaking"]),
        ("project_management", "Project Management", False, ["agile", "scrum"]),
    ],
}

# Build reverse alias lookup at import time.
_ALIAS_TO_SLUG: dict[str, str] = {}
_SLUG_TO_NAME: dict[str, str] = {}
for _cat, _skills in CATEGORIES.items():
    for _slug, _name, _has_assessment, _aliases in _skills:
        _SLUG_TO_NAME[_slug] = _name
        _ALIAS_TO_SLUG[_name.lower()] = _slug
        _ALIAS_TO_SLUG[_slug.replace("_", " ")] = _slug
        for _a in _aliases:
            _ALIAS_TO_SLUG[_a.lower()] = _slug

_NON_ALNUM = re.compile(r"[^a-z0-9+#]+")


def _normalize_key(text: str) -> str:
    return _NON_ALNUM.sub(" ", text.strip().lower()).strip()


def normalize_skill_name(raw: str) -> tuple[str, str] | None:
    """Return ``(slug, canonical_name)`` for a raw skill string, or ``None``.

    Matching is exact against the normalised alias map. Unknown skills are
    intentionally NOT fabricated into canonical skills.
    """
    if not raw:
        return None
    key = _normalize_key(raw)
    slug = _ALIAS_TO_SLUG.get(key)
    if slug:
        return slug, _SLUG_TO_NAME[slug]
    # try first token / simple variants (e.g. "Python (advanced)")
    first = key.split(" ")[0]
    slug = _ALIAS_TO_SLUG.get(first)
    if slug:
        return slug, _SLUG_TO_NAME[slug]
    return None


def slug_to_name(slug: str) -> str | None:
    return _SLUG_TO_NAME.get(slug)


def all_slugs() -> list[str]:
    return list(_SLUG_TO_NAME.keys())


def find_skills_in_text(text: str) -> list[tuple[str, str]]:
    """Deterministically find canonical skills mentioned in free text.

    Returns a list of ``(slug, matched_text)`` ordered by first appearance.
    Uses word-boundary matching to avoid false positives.
    """
    found: dict[str, str] = {}
    haystack = f" {_normalize_key(text)} "
    for alias, slug in _ALIAS_TO_SLUG.items():
        needle = f" {alias} "
        if needle in haystack:
            found.setdefault(slug, alias)
    # Preserve alias keys used with symbols like c++/c# by a second symbol pass.
    for alias, slug in _ALIAS_TO_SLUG.items():
        if any(ch in alias for ch in "+#"):
            if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", text.lower()):
                found.setdefault(slug, alias)
    return [(slug, matched) for slug, matched in found.items()]
