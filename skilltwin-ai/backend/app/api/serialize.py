"""Serialization helpers shared across routers."""
from __future__ import annotations

import datetime as dt

from sqlalchemy.orm import Session

from app.models.enums import EmploymentType, WorkMode
from app.models.job import Job
from app.models.user import StudentProfile
from app.schemas.job import JobBrief, JobDetail
from app.schemas.auth import ProfilePublic


def _split(value: str | None) -> list[str]:
    if not value:
        return []
    return [v.strip() for v in value.split(",") if v.strip()]


def _join(values: list[str] | None) -> str | None:
    if not values:
        return None
    return ",".join(v.strip() for v in values if v.strip())


def profile_to_public(profile: StudentProfile) -> ProfilePublic:
    return ProfilePublic(
        id=profile.id,
        display_name=profile.display_name,
        degree=profile.degree,
        institution=profile.institution,
        graduation_year=profile.graduation_year,
        experience_years=profile.experience_years,
        bio=profile.bio,
        target_roles=_split(profile.target_roles),
        preferred_cities=_split(profile.preferred_cities),
        preferred_states=_split(profile.preferred_states),
        preferred_country=profile.preferred_country,
        work_mode=WorkMode(profile.work_mode or WorkMode.UNKNOWN.value),
        employment_preference=profile.employment_preference,
        expected_salary_min=profile.expected_salary_min,
        expected_salary_max=profile.expected_salary_max,
        salary_currency=profile.salary_currency,
        available_from=profile.available_from,
        profile_completeness=profile.profile_completeness,
    )


def job_to_brief(db: Session, job: Job, *, match_score: float | None = None,
                 eligibility_status: str | None = None) -> JobBrief:
    company_name = None
    if job.company_id:
        from app.models.job import Company

        company = db.get(Company, job.company_id)
        company_name = company.name if company else None
    source = db.get(type(job.source), job.source_id) if job.source_id else None
    return JobBrief(
        id=job.id,
        title=job.title,
        company_name=company_name,
        location=job.location,
        city=job.city,
        state=job.state,
        country=job.country,
        work_mode=WorkMode(job.work_mode or WorkMode.UNKNOWN.value),
        employment_type=EmploymentType(job.employment_type or EmploymentType.UNKNOWN.value),
        is_internship=job.is_internship,
        is_entry_level=job.is_entry_level,
        salary_min=job.salary_min,
        salary_max=job.salary_max,
        salary_currency=job.salary_currency,
        salary_period=job.salary_period,
        required_skills=list(job.required_skills or []),
        preferred_skills=list(job.preferred_skills or []),
        posted_at=job.posted_at,
        first_seen_at=job.first_seen_at,
        last_checked_at=job.last_checked_at,
        last_verified_at=job.last_verified_at,
        status=job.status,
        verification_status=job.verification_status,
        is_demo=job.is_demo,
        source_key=source.key if source else None,
        source_name=source.name if source else None,
        apply_url=job.apply_url,
        match_score=match_score,
        eligibility_status=eligibility_status,
    )


def job_to_detail(db: Session, job: Job, *, match_score: float | None = None,
                  eligibility_status: str | None = None) -> JobDetail:
    brief = job_to_brief(db, job, match_score=match_score, eligibility_status=eligibility_status)
    return JobDetail(
        **brief.model_dump(),
        description=job.description,
        description_sha256=job.description_sha256,
        experience_min_years=job.experience_min_years,
        experience_max_years=job.experience_max_years,
        required_degree=job.required_degree,
        min_graduation_year=job.min_graduation_year,
        application_deadline=job.application_deadline,
        source_url=job.source_url,
        requirements_extracted=job.requirements_extracted,
    )
