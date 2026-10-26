"""Job source, company, job, requirement and match models."""
from __future__ import annotations

import datetime as dt

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import (
    EligibilityStatus,
    EmploymentType,
    JobStatus,
    VerificationStatus,
    WorkMode,
)
from app.models.mixins import TimestampMixin


class JobSource(Base, TimestampMixin):
    __tablename__ = "job_sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    provider_type: Mapped[str] = mapped_column(String(50), nullable=False)  # adzuna, mock
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    requires_credentials: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_configured: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    config_status: Mapped[str | None] = mapped_column(Text)
    attribution: Mapped[str | None] = mapped_column(Text)
    terms_url: Mapped[str | None] = mapped_column(String(400))

    last_success_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    last_attempt_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)


class Company(Base, TimestampMixin):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(300), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(300), index=True, nullable=False)
    website: Mapped[str | None] = mapped_column(String(400))
    location: Mapped[str | None] = mapped_column(String(200))

    jobs: Mapped[list["Job"]] = relationship(back_populates="company")


class Job(Base, TimestampMixin):
    __tablename__ = "jobs"
    __table_args__ = (
        UniqueConstraint("source_id", "external_id", name="uq_source_external_job"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(
        ForeignKey("job_sources.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    external_id: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    company_id: Mapped[int | None] = mapped_column(
        ForeignKey("companies.id", ondelete="SET NULL"), index=True
    )

    title: Mapped[str] = mapped_column(String(400), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    description_sha256: Mapped[str | None] = mapped_column(String(64))

    location: Mapped[str | None] = mapped_column(String(300))
    city: Mapped[str | None] = mapped_column(String(120), index=True)
    state: Mapped[str | None] = mapped_column(String(120))
    country: Mapped[str | None] = mapped_column(String(80), index=True)
    work_mode: Mapped[str] = mapped_column(String(20), default=WorkMode.UNKNOWN.value)
    employment_type: Mapped[str] = mapped_column(
        String(20), default=EmploymentType.UNKNOWN.value, index=True
    )
    is_internship: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_entry_level: Mapped[bool | None] = mapped_column(Boolean)

    experience_min_years: Mapped[float | None] = mapped_column(Float)
    experience_max_years: Mapped[float | None] = mapped_column(Float)
    required_degree: Mapped[str | None] = mapped_column(String(200))
    min_graduation_year: Mapped[int | None] = mapped_column(Integer)

    salary_min: Mapped[float | None] = mapped_column(Float)
    salary_max: Mapped[float | None] = mapped_column(Float)
    salary_currency: Mapped[str | None] = mapped_column(String(8))
    salary_period: Mapped[str | None] = mapped_column(String(20))

    required_skills: Mapped[list | None] = mapped_column(JSON)
    preferred_skills: Mapped[list | None] = mapped_column(JSON)
    requirements_extracted: Mapped[dict | None] = mapped_column(JSON)
    requirements_extracted_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))

    posted_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    application_deadline: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))

    source_url: Mapped[str | None] = mapped_column(String(800))
    apply_url: Mapped[str | None] = mapped_column(String(800))

    status: Mapped[str] = mapped_column(String(30), default=JobStatus.OPEN_UNVERIFIED.value, index=True)
    verification_status: Mapped[str] = mapped_column(
        String(30), default=VerificationStatus.UNVERIFIED.value
    )
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    first_seen_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: dt.datetime.now(dt.timezone.utc), nullable=False
    )
    last_checked_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    last_verified_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))

    source: Mapped["JobSource"] = relationship()
    company: Mapped["Company | None"] = relationship(back_populates="jobs")
    requirements: Mapped[list["JobRequirement"]] = relationship(
        back_populates="job", cascade="all, delete-orphan"
    )


class JobRequirement(Base, TimestampMixin):
    __tablename__ = "job_requirements"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    skill_id: Mapped[int | None] = mapped_column(ForeignKey("skills.id", ondelete="SET NULL"))
    raw_text: Mapped[str] = mapped_column(String(300), nullable=False)
    requirement_type: Mapped[str] = mapped_column(String(30), nullable=False)  # required|preferred
    weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    source: Mapped[str] = mapped_column(String(30), default="heuristic", nullable=False)

    job: Mapped["Job"] = relationship(back_populates="requirements")


class JobMatch(Base, TimestampMixin):
    """A persisted, explainable match between a student and a job."""

    __tablename__ = "job_matches"
    __table_args__ = (
        UniqueConstraint("user_id", "job_id", name="uq_user_job_match"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    job_id: Mapped[int] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), index=True, nullable=False
    )

    overall_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    eligibility_status: Mapped[str] = mapped_column(
        String(50), default=EligibilityStatus.ELIGIBILITY_UNKNOWN.value
    )
    eligibility_reasons: Mapped[list | None] = mapped_column(JSON)

    components: Mapped[dict | None] = mapped_column(JSON)
    matched_skills: Mapped[list | None] = mapped_column(JSON)
    missing_skills: Mapped[list | None] = mapped_column(JSON)
    weak_skills: Mapped[list | None] = mapped_column(JSON)
    explanation: Mapped[str | None] = mapped_column(Text)
    uncertainty_notes: Mapped[list | None] = mapped_column(JSON)

    scoring_model_version: Mapped[str] = mapped_column(String(20), default="1.0", nullable=False)
    job_description_hash: Mapped[str | None] = mapped_column(String(64))
    calculated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: dt.datetime.now(dt.timezone.utc), nullable=False
    )

    user: Mapped["User"] = relationship()  # noqa: F821
    job: Mapped["Job"] = relationship()


class JobSyncLog(Base, TimestampMixin):
    __tablename__ = "job_sync_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(
        ForeignKey("job_sources.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    started_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    fetched: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    imported: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duplicates_skipped: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    closed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    message: Mapped[str | None] = mapped_column(Text)

    source: Mapped["JobSource"] = relationship()
