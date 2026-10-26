"""Mock job provider.

Returns a fixed set of clearly-labelled DEMONSTRATION listings. Every job has
``is_demo=True`` and is never presented as a real, active vacancy. This lets
the full product flow be developed and tested without live credentials.
"""
from __future__ import annotations

import datetime as dt

from app.services.jobs.base import FetchResult, JobSource, NormalizedJob

_DEMO = [
    {
        "external_id": "demo-1001",
        "title": "Junior Data Analyst",
        "company_name": "Northwind Analytics (DEMO)",
        "description": (
            "We are looking for a Junior Data Analyst. Required: strong SQL, Excel and "
            "data analysis skills. Preferred: Power BI and Python. You will build "
            "reports, write SQL queries and present insights.\n"
            "Requirements: BCA or B.Sc degree. 0-1 years experience."
        ),
        "city": "Bengaluru",
        "state": "Karnataka",
        "country": "India",
        "work_mode": "HYBRID",
        "employment_type": "FULL_TIME",
        "is_entry_level": True,
        "required_skills": ["SQL", "Microsoft Excel", "Data Analysis"],
        "preferred_skills": ["Power BI", "Python"],
        "salary_min": 300000,
        "salary_max": 450000,
        "salary_currency": "INR",
        "salary_period": "YEAR",
        "required_degree": "BCA",
    },
    {
        "external_id": "demo-1002",
        "title": "SQL Developer Intern",
        "company_name": "Cobalt Systems (DEMO)",
        "description": (
            "6-month internship for a SQL Developer. Required: SQL, database design and "
            "PostgreSQL. You will write joins, subqueries and optimise queries.\n"
            "Eligibility: final-year students, 0 years experience."
        ),
        "city": "Pune",
        "state": "Maharashtra",
        "country": "India",
        "work_mode": "ONSITE",
        "employment_type": "INTERNSHIP",
        "is_internship": True,
        "is_entry_level": True,
        "required_skills": ["SQL", "PostgreSQL", "Database Design"],
        "preferred_skills": ["MySQL"],
        "salary_min": 15000,
        "salary_max": 25000,
        "salary_currency": "INR",
        "salary_period": "MONTH",
    },
    {
        "external_id": "demo-1003",
        "title": "Python Developer (Fresher)",
        "company_name": "Vertex Labs (DEMO)",
        "description": (
            "Build REST APIs with Python and FastAPI. Required: Python, REST APIs, Git. "
            "Preferred: PostgreSQL, Docker. 0-2 years experience, Bachelor's degree."
        ),
        "city": "Hyderabad",
        "state": "Telangana",
        "country": "India",
        "work_mode": "REMOTE",
        "employment_type": "FULL_TIME",
        "is_entry_level": True,
        "required_skills": ["Python", "REST APIs", "Git"],
        "preferred_skills": ["PostgreSQL", "Docker", "FastAPI"],
        "salary_min": 400000,
        "salary_max": 700000,
        "salary_currency": "INR",
        "salary_period": "YEAR",
        "required_degree": "Bachelor",
    },
    {
        "external_id": "demo-1004",
        "title": "Business Intelligence Analyst",
        "company_name": "Meridian Retail (DEMO)",
        "description": (
            "Create dashboards and reports. Required: Power BI, SQL, Microsoft Excel. "
            "Preferred: Tableau, data visualization. 1-3 years experience."
        ),
        "city": "Mumbai",
        "state": "Maharashtra",
        "country": "India",
        "work_mode": "HYBRID",
        "employment_type": "FULL_TIME",
        "is_entry_level": False,
        "required_skills": ["Power BI", "SQL", "Microsoft Excel"],
        "preferred_skills": ["Tableau", "Data Visualization"],
        "salary_min": 500000,
        "salary_max": 800000,
        "salary_currency": "INR",
        "salary_period": "YEAR",
    },
    {
        "external_id": "demo-1005",
        "title": "Frontend Developer (React)",
        "company_name": "Pixel Studio (DEMO)",
        "description": (
            "Build web apps with React and TypeScript. Required: React, JavaScript, HTML, CSS. "
            "Preferred: Next.js, Tailwind CSS. 0-2 years experience."
        ),
        "city": "Remote",
        "country": "India",
        "work_mode": "REMOTE",
        "employment_type": "FULL_TIME",
        "is_entry_level": True,
        "required_skills": ["React", "JavaScript", "HTML", "CSS"],
        "preferred_skills": ["Next.js", "TypeScript", "Tailwind CSS"],
        "salary_min": 350000,
        "salary_max": 600000,
        "salary_currency": "INR",
        "salary_period": "YEAR",
    },
    {
        "external_id": "demo-1006",
        "title": "Data Science Intern",
        "company_name": "Helix AI (DEMO)",
        "description": (
            "Internship in data science. Required: Python, Pandas, statistics. "
            "Preferred: Machine Learning, scikit-learn. Final-year students."
        ),
        "city": "Chennai",
        "state": "Tamil Nadu",
        "country": "India",
        "work_mode": "HYBRID",
        "employment_type": "INTERNSHIP",
        "is_internship": True,
        "is_entry_level": True,
        "required_skills": ["Python", "Pandas", "Statistics"],
        "preferred_skills": ["Machine Learning"],
        "salary_min": 20000,
        "salary_max": 30000,
        "salary_currency": "INR",
        "salary_period": "MONTH",
    },
]


class MockJobSource(JobSource):
    key = "mock"
    name = "SkillTwin Demo Listings"
    provider_type = "mock"
    is_demo = True
    requires_credentials = False
    attribution = "Demonstration data generated by SkillTwin AI. NOT real vacancies."
    terms_url = None

    def is_configured(self) -> bool:
        return True

    def config_status(self) -> str:
        return "Enabled (demonstration data only)."

    def fetch(self, *, query: str | None = None, location: str | None = None,
              limit: int = 50) -> FetchResult:
        now = dt.datetime.now(dt.timezone.utc)
        jobs: list[NormalizedJob] = []
        for item in _DEMO:
            if query and query.lower() not in item["title"].lower():
                continue
            if location and location.lower() not in (item.get("city") or "").lower():
                continue
            jobs.append(
                NormalizedJob(
                    external_id=item["external_id"],
                    title=item["title"],
                    company_name=item["company_name"],
                    description=item["description"],
                    location=item.get("city"),
                    city=item.get("city"),
                    state=item.get("state"),
                    country=item.get("country"),
                    work_mode=item.get("work_mode", "UNKNOWN"),
                    employment_type=item.get("employment_type", "UNKNOWN"),
                    is_internship=item.get("is_internship", False),
                    is_entry_level=item.get("is_entry_level"),
                    salary_min=item.get("salary_min"),
                    salary_max=item.get("salary_max"),
                    salary_currency=item.get("salary_currency"),
                    salary_period=item.get("salary_period"),
                    required_degree=item.get("required_degree"),
                    posted_at=now,
                    source_url=None,
                    apply_url=None,
                    is_demo=True,
                    verification_status="UNVERIFIED",
                    status="OPEN_UNVERIFIED",
                    extra={
                        "demo": True,
                        "required_skills": item.get("required_skills", []),
                        "preferred_skills": item.get("preferred_skills", []),
                    },
                )
            )
        return FetchResult(jobs=jobs[:limit], fetched=len(jobs[:limit]), raw_total=len(jobs),
                           notes="Demonstration listings (not real vacancies).")
