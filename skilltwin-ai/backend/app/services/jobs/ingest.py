"""Job ingestion: normalisation, de-duplication, requirement extraction and
freshness transitions.

Design rules enforced here:

* Jobs are keyed by ``(source_id, external_id)`` so refreshing a source never
  creates duplicates.
* A job that disappears from a fetch is NOT immediately closed; it becomes
  ``STALE`` and only ``EXPIRED`` after a configurable grace period.
* A successful API response does not prove a vacancy is open, so new jobs are
  ``OPEN_UNVERIFIED`` and ``verification_status`` stays ``SOURCE_REPORTED``.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import logging
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import EvidenceSource, JobStatus, VerificationStatus
from app.models.job import Company, Job, JobRequirement, JobSource, JobSyncLog
from app.services.ai.factory import get_ai_provider
from app.services.jobs.base import FetchResult, NormalizedJob
from app.services.skills.skill_service import resolve_skill

logger = logging.getLogger("skilltwin.jobs")

STALE_AFTER_DAYS = 21
EXPIRE_AFTER_DAYS = 60

_WS = re.compile(r"\s+")
_SUFFIXES = re.compile(r"\b(pvt|private|ltd|limited|inc|llc|corp|corporation|company|co)\b", re.I)


def normalize_company_name(name: str) -> str:
    cleaned = _WS.sub(" ", (name or "").strip().lower())
    cleaned = _SUFFIXES.sub("", cleaned)
    cleaned = re.sub(r"[^a-z0-9 ]", "", cleaned)
    return _WS.sub(" ", cleaned).strip()


def get_or_create_company(db: Session, name: str) -> Company:
    normalized = normalize_company_name(name)
    company = db.scalar(select(Company).where(Company.normalized_name == normalized))
    if company is None:
        company = Company(name=name[:300], normalized_name=normalized)
        db.add(company)
        db.flush()
    return company


def description_hash(description: str | None) -> str | None:
    if not description:
        return None
    return hashlib.sha256(description.encode("utf-8")).hexdigest()


def _apply_requirements(db: Session, job: Job, required: list[str], preferred: list[str]) -> None:
    # Remove previous requirement rows and rebuild.
    for row in db.scalars(select(JobRequirement).where(JobRequirement.job_id == job.id)).all():
        db.delete(row)
    db.flush()

    req_canonical: list[str] = []
    pref_canonical: list[str] = []
    for names, bucket, rtype in (
        (required, req_canonical, "required"),
        (preferred, pref_canonical, "preferred"),
    ):
        for raw in names:
            skill = resolve_skill(db, raw, create_if_unknown=True)
            canonical = skill.name if skill else raw
            if canonical in req_canonical or canonical in pref_canonical:
                continue
            bucket.append(canonical)
            db.add(
                JobRequirement(
                    job_id=job.id,
                    skill_id=skill.id if skill else None,
                    raw_text=raw[:300],
                    requirement_type=rtype,
                    weight=1.0,
                    source="normalised",
                )
            )
    job.required_skills = req_canonical
    job.preferred_skills = pref_canonical


def extract_and_store_requirements(db: Session, job: Job) -> None:
    """Stage B: turn the description into structured requirements."""
    provider = get_ai_provider()
    try:
        extraction = provider.extract_job_requirements(job.description or "")
        required = list(extraction.required_skills)
        preferred = list(extraction.preferred_skills)
        responsibilities = extraction.responsibilities
        education = extraction.education
        experience = extraction.experience
        used_mock = extraction.used_mock
    except Exception as exc:  # noqa: BLE001 - fall back to deterministic extraction
        logger.warning("AI requirement extraction failed, using heuristics: %s", exc)
        required, preferred, responsibilities, education, experience, used_mock = _heuristic_extract(job)

    # Merge deterministic skill hits so nothing in the text is missed.
    deterministic_required, deterministic_preferred, _, _, _, _ = _heuristic_extract(job)
    for name in deterministic_required:
        if name not in required:
            required.append(name)
    for name in deterministic_preferred:
        if name not in preferred and name not in required:
            preferred.append(name)

    _apply_requirements(db, job, required, preferred)
    job.requirements_extracted = {
        "required_skills": required,
        "preferred_skills": preferred,
        "responsibilities": responsibilities,
        "education": education,
        "experience": experience,
        "used_mock_ai": used_mock,
    }
    job.requirements_extracted_at = dt.datetime.now(dt.timezone.utc)
    if education and not job.required_degree:
        job.required_degree = education[:200]
    db.flush()


def _heuristic_extract(job: Job) -> tuple[list[str], list[str], list[str], str | None, str | None, bool]:
    from app.services.ai.mock import MockAIProvider

    extraction = MockAIProvider().extract_job_requirements(job.description or "")
    return (
        extraction.required_skills,
        extraction.preferred_skills,
        extraction.responsibilities,
        extraction.education,
        extraction.experience,
        True,
    )


def upsert_job(db: Session, source_row: JobSource, nj: NormalizedJob) -> tuple[Job, bool, bool]:
    """Insert or update a job. Returns ``(job, created, updated)``."""
    now = dt.datetime.now(dt.timezone.utc)
    job = db.scalar(
        select(Job).where(Job.source_id == source_row.id, Job.external_id == nj.external_id)
    )
    created = False
    updated = False
    is_new = job is None
    if is_new:
        job = Job(source_id=source_row.id, external_id=nj.external_id, first_seen_at=now)
        db.add(job)

    changed = False
    for field in (
        "title", "description", "location", "city", "state", "country", "work_mode",
        "employment_type", "is_internship", "is_entry_level", "experience_min_years",
        "experience_max_years", "salary_min", "salary_max", "salary_currency",
        "salary_period", "posted_at", "application_deadline", "source_url", "apply_url",
        "is_demo",
    ):
        value = getattr(nj, field)
        if value is not None and getattr(job, field) != value:
            setattr(job, field, value)
            changed = True
    if not job.required_degree and nj.required_degree:
        job.required_degree = nj.required_degree

    # Resolve the company after the scalar fields are populated so that the
    # flush performed here does not insert a Job row with NULL required fields.
    company = get_or_create_company(db, nj.company_name)
    job.company_id = company.id
    created = is_new

    new_hash = description_hash(nj.description)
    if new_hash and new_hash != job.description_sha256:
        job.description_sha256 = new_hash
        changed = True

    # Freshness: a job seen in this fetch is (re)marked unverified but active.
    job.last_checked_at = now
    job.status = JobStatus.OPEN_UNVERIFIED.value
    # Verification status is only ever "source reported" here; we never claim
    # employer confirmation that we do not actually have.
    if nj.verification_status == VerificationStatus.SOURCE_REPORTED.value:
        job.verification_status = VerificationStatus.SOURCE_REPORTED.value

    if created or changed or not job.requirements_extracted:
        db.flush()
        extract_and_store_requirements(db, job)

    if not created:
        updated = True
    db.flush()
    return job, created, updated


def apply_freshness(db: Session, source_row: JobSource, seen_external_ids: set[str]) -> int:
    """Mark unseen jobs stale/expired. Never instantly closes listings."""
    now = dt.datetime.now(dt.timezone.utc)
    closed = 0
    jobs = db.scalars(
        select(Job).where(
            Job.source_id == source_row.id,
            Job.status.in_([JobStatus.OPEN_CONFIRMED.value, JobStatus.OPEN_UNVERIFIED.value]),
        )
    ).all()
    for job in jobs:
        if job.external_id in seen_external_ids:
            continue
        ref = job.last_checked_at or job.first_seen_at
        ref = ref.replace(tzinfo=dt.timezone.utc) if ref and ref.tzinfo is None else ref
        age_days = (now - ref).days if ref else 0
        if age_days >= EXPIRE_AFTER_DAYS:
            job.status = JobStatus.EXPIRED.value
            job.verification_status = VerificationStatus.SOURCE_CLOSED.value
            closed += 1
        elif age_days >= STALE_AFTER_DAYS:
            job.status = JobStatus.STALE.value
            closed += 1
    db.flush()
    return closed


def sync_source(db: Session, source_key: str, *, query: str | None = None,
                location: str | None = None, limit: int = 50) -> JobSyncLog:
    from app.services.jobs.factory import get_source

    source_row = db.scalar(select(JobSource).where(JobSource.key == source_key))
    if source_row is None:
        raise KeyError(f"Unknown job source '{source_key}'")

    started = dt.datetime.now(dt.timezone.utc)
    log = JobSyncLog(source_id=source_row.id, status="FAILED", started_at=started)
    db.add(log)
    db.flush()

    try:
        source = get_source(source_key)
        if not source.is_configured():
            source_row.last_attempt_at = started
            source_row.config_status = source.config_status()
            log.status = "SKIPPED"
            log.message = source.config_status()
            log.finished_at = dt.datetime.now(dt.timezone.utc)
            db.commit()
            return log

        result: FetchResult = source.fetch(query=query, location=location, limit=limit)
        seen: set[str] = set()
        created = updated = 0
        for nj in result.jobs:
            if not nj.external_id or not nj.title:
                continue
            _job, was_created, was_updated = upsert_job(db, source_row, nj)
            seen.add(nj.external_id)
            if was_created:
                created += 1
            elif was_updated:
                updated += 1

        closed = apply_freshness(db, source_row, seen)
        finished = dt.datetime.now(dt.timezone.utc)
        log.status = "SUCCESS"
        log.fetched = result.fetched
        log.imported = created
        log.updated = updated
        log.duplicates_skipped = max(0, result.fetched - created - updated)
        log.closed = closed
        log.finished_at = finished
        log.duration_ms = int((finished - started).total_seconds() * 1000)
        log.message = result.notes
        source_row.last_success_at = finished
        source_row.last_attempt_at = started
        source_row.last_error = None
        db.commit()
    except Exception as exc:  # noqa: BLE001
        finished = dt.datetime.now(dt.timezone.utc)
        log.status = "FAILED"
        log.finished_at = finished
        log.duration_ms = int((finished - started).total_seconds() * 1000)
        log.message = str(exc)[:500]
        source_row.last_attempt_at = started
        source_row.last_error = str(exc)[:500]
        db.commit()
        logger.warning("Job sync failed for source %s: %s", source_key, exc)
    return log
