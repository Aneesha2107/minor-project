"""Job, job-source, match and admin schemas."""
from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import (
    EligibilityStatus,
    EmploymentType,
    JobStatus,
    SkillMatchLevel,
    VerificationStatus,
    WorkMode,
)


class CompanyPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    website: str | None
    location: str | None


class JobSourcePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    key: str
    name: str
    provider_type: str
    is_demo: bool
    is_enabled: bool
    requires_credentials: bool
    is_configured: bool
    config_status: str | None
    attribution: str | None
    terms_url: str | None
    last_success_at: dt.datetime | None
    last_attempt_at: dt.datetime | None
    last_error: str | None


class JobBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    company_name: str | None = None
    location: str | None
    city: str | None
    state: str | None
    country: str | None
    work_mode: WorkMode
    employment_type: EmploymentType
    is_internship: bool
    is_entry_level: bool | None
    salary_min: float | None
    salary_max: float | None
    salary_currency: str | None
    salary_period: str | None
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    posted_at: dt.datetime | None
    first_seen_at: dt.datetime | None
    last_checked_at: dt.datetime | None
    last_verified_at: dt.datetime | None
    status: JobStatus
    verification_status: VerificationStatus
    is_demo: bool
    source_key: str | None = None
    source_name: str | None = None
    apply_url: str | None
    match_score: float | None = None
    eligibility_status: EligibilityStatus | None = None


class JobDetail(JobBrief):
    description: str | None
    description_sha256: str | None
    experience_min_years: float | None
    experience_max_years: float | None
    required_degree: str | None
    min_graduation_year: int | None
    application_deadline: dt.datetime | None
    source_url: str | None
    requirements_extracted: dict | None


class SkillAlignment(BaseModel):
    skill_id: int | None
    name: str
    requirement_type: str
    level: SkillMatchLevel
    evidence_status: str | None = None
    best_assessment_score: float | None = None


class MatchComponent(BaseModel):
    key: str
    label: str
    weight: float
    score: float  # 0-1
    weighted: float
    detail: str | None = None


class MatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    job_id: int
    overall_score: float
    eligibility_status: EligibilityStatus
    eligibility_reasons: list[str] = Field(default_factory=list)
    components: list[MatchComponent] = Field(default_factory=list)
    matched_skills: list[SkillAlignment] = Field(default_factory=list)
    missing_skills: list[SkillAlignment] = Field(default_factory=list)
    weak_skills: list[SkillAlignment] = Field(default_factory=list)
    explanation: str | None
    uncertainty_notes: list[str] = Field(default_factory=list)
    scoring_model_version: str
    calculated_at: dt.datetime | None = None
    job: JobDetail | None = None


class JobSearchFilters(BaseModel):
    q: str | None = None
    company: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None
    work_mode: WorkMode | None = None
    employment_type: EmploymentType | None = None
    is_internship: bool | None = None
    entry_level: bool | None = None
    degree: str | None = None
    graduation_year: int | None = None
    skills: list[str] = Field(default_factory=list)
    salary_min: float | None = None
    posted_after: dt.date | None = None
    status: JobStatus | None = None
    source_key: str | None = None
    include_demo: bool = True
    sort: str = "relevance"  # relevance | posted_desc | freshness
    page: int = 1
    page_size: int = 20


class JobSyncLogPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_id: int
    status: str
    started_at: dt.datetime
    finished_at: dt.datetime | None
    duration_ms: int | None
    fetched: int
    imported: int
    updated: int
    duplicates_skipped: int
    closed: int
    message: str | None


class AdminOverview(BaseModel):
    sources: list[JobSourcePublic]
    recent_syncs: list[JobSyncLogPublic]
    total_jobs: int
    demo_jobs: int
    live_jobs: int
    total_users: int
    config: dict
