"""Job discovery, job detail and match endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.serialize import job_to_brief, job_to_detail
from app.db.session import get_db
from app.models.enums import JobStatus
from app.models.job import Company, Job, JobMatch, JobSource
from app.models.user import User
from app.schemas.common import Page
from app.schemas.job import JobBrief, JobDetail, JobSearchFilters, MatchResponse
from app.services.matching.engine import compute_match

router = APIRouter(tags=["jobs"])


def _apply_filters(stmt, filters: JobSearchFilters, db: Session):
    if filters.q:
        like = f"%{filters.q.lower()}%"
        stmt = stmt.where(
            or_(func.lower(Job.title).like(like), func.lower(Job.description).like(like))
        )
    if filters.company:
        stmt = stmt.join(Company, Job.company_id == Company.id).where(
            func.lower(Company.name).like(f"%{filters.company.lower()}%")
        )
    if filters.city:
        stmt = stmt.where(func.lower(Job.city).like(f"%{filters.city.lower()}%"))
    if filters.state:
        stmt = stmt.where(func.lower(Job.state).like(f"%{filters.state.lower()}%"))
    if filters.country:
        stmt = stmt.where(func.lower(Job.country) == filters.country.lower())
    if filters.work_mode:
        stmt = stmt.where(Job.work_mode == filters.work_mode.value)
    if filters.employment_type:
        stmt = stmt.where(Job.employment_type == filters.employment_type.value)
    if filters.is_internship is not None:
        stmt = stmt.where(Job.is_internship.is_(filters.is_internship))
    if filters.entry_level is not None:
        stmt = stmt.where(Job.is_entry_level.is_(filters.entry_level))
    if filters.degree:
        stmt = stmt.where(func.lower(Job.required_degree).like(f"%{filters.degree.lower()}%"))
    if filters.salary_min is not None:
        stmt = stmt.where(Job.salary_max.isnot(None), Job.salary_max >= filters.salary_min)
    if filters.posted_after:
        stmt = stmt.where(Job.posted_at.isnot(None), func.date(Job.posted_at) >= filters.posted_after)
    if filters.status:
        stmt = stmt.where(Job.status == filters.status.value)
    if filters.source_key:
        stmt = stmt.join(JobSource, Job.source_id == JobSource.id).where(JobSource.key == filters.source_key)
    if not filters.include_demo:
        stmt = stmt.where(Job.is_demo.is_(False))
    return stmt


@router.get("/jobs", response_model=Page[JobBrief])
def search_jobs(
    q: str | None = None,
    company: str | None = None,
    city: str | None = None,
    state_: str | None = Query(default=None, alias="state"),
    country: str | None = None,
    work_mode: str | None = None,
    employment_type: str | None = None,
    is_internship: bool | None = None,
    entry_level: bool | None = None,
    degree: str | None = None,
    skills: str | None = None,
    salary_min: float | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    source_key: str | None = None,
    include_demo: bool = True,
    sort: str = "relevance",
    page: int = 1,
    page_size: int = 20,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Page[JobBrief]:
    from app.models.enums import EmploymentType, WorkMode

    skill_list = [s.strip() for s in (skills or "").split(",") if s.strip()]
    filters = JobSearchFilters(
        q=q, company=company, city=city, state=state_, country=country,
        work_mode=WorkMode(work_mode) if work_mode in WorkMode._value2member_map_ else None,
        employment_type=EmploymentType(employment_type) if employment_type in EmploymentType._value2member_map_ else None,
        is_internship=is_internship, entry_level=entry_level, degree=degree,
        skills=skill_list, salary_min=salary_min, status=(
            JobStatus(status_filter) if status_filter in JobStatus._value2member_map_ else None
        ),
        source_key=source_key, include_demo=include_demo, sort=sort,
        page=max(1, page), page_size=min(100, max(1, page_size)),
    )

    stmt = select(Job)
    stmt = _apply_filters(stmt, filters, db)
    if filters.status is None:
        stmt = stmt.where(Job.status != JobStatus.EXPIRED.value)

    jobs = db.scalars(stmt).all()
    # Client-side skill filtering on the JSON skill lists (portable across DBs).
    if filters.skills:
        wanted = {s.lower() for s in filters.skills}
        jobs = [
            j for j in jobs
            if wanted & {s.lower() for s in (j.required_skills or []) + (j.preferred_skills or [])}
        ]

    # Annotate with the user's stored match (if any).
    match_map = {
        m.job_id: m for m in db.scalars(
            select(JobMatch).where(JobMatch.user_id == user.id,
                                   JobMatch.job_id.in_([j.id for j in jobs] or [0]))
        ).all()
    }

    def sort_key(job: Job):
        m = match_map.get(job.id)
        if sort == "posted_desc":
            return job.posted_at.timestamp() if job.posted_at else 0
        if sort == "freshness":
            return job.last_checked_at.timestamp() if job.last_checked_at else 0
        return m.overall_score if m else 0.0

    jobs.sort(key=sort_key, reverse=True)

    total = len(jobs)
    start = (filters.page - 1) * filters.page_size
    page_items = jobs[start:start + filters.page_size]
    items = []
    for job in page_items:
        m = match_map.get(job.id)
        items.append(
            job_to_brief(db, job,
                         match_score=m.overall_score if m else None,
                         eligibility_status=m.eligibility_status if m else None)
        )
    return Page[JobBrief](
        items=items, total=total, page=filters.page, page_size=filters.page_size,
        pages=(total + filters.page_size - 1) // filters.page_size,
    )


@router.get("/jobs/sources")
def list_sources(db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(select(JobSource)).all()
    return [
        {
            "key": s.key, "name": s.name, "is_demo": s.is_demo, "is_enabled": s.is_enabled,
            "is_configured": s.is_configured, "config_status": s.config_status,
            "attribution": s.attribution, "last_success_at": s.last_success_at,
        }
        for s in rows
    ]


@router.post("/jobs/sync-demo")
def sync_demo(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    """Load clearly-labelled DEMO listings. Only available in development mode."""
    from app.core.config import settings as _settings
    from app.services.jobs.factory import ensure_source_rows
    from app.services.jobs.ingest import sync_source

    if _settings.app_env == "production" or "mock" not in _settings.enabled_job_providers:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo listings are only available in development mode.",
        )
    ensure_source_rows(db)
    log = sync_source(db, "mock")
    return {
        "status": log.status,
        "imported": log.imported,
        "updated": log.updated,
        "message": "Demonstration listings loaded (NOT real vacancies).",
    }


def _get_owned_job(db: Session, job_id: int) -> Job:
    job = db.get(Job, job_id)
    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    return job


@router.get("/jobs/{job_id}", response_model=JobDetail)
def get_job(job_id: int, user: User = Depends(get_current_user),
            db: Session = Depends(get_db)) -> JobDetail:
    job = _get_owned_job(db, job_id)
    match = db.scalar(select(JobMatch).where(JobMatch.user_id == user.id, JobMatch.job_id == job.id))
    return job_to_detail(db, job,
                         match_score=match.overall_score if match else None,
                         eligibility_status=match.eligibility_status if match else None)


@router.post("/jobs/{job_id}/match", response_model=MatchResponse)
def match_job(job_id: int, user: User = Depends(get_current_user),
              db: Session = Depends(get_db)) -> MatchResponse:
    job = _get_owned_job(db, job_id)
    match = compute_match(db, user, job, persist=True)
    db.commit()
    db.refresh(match)
    return MatchResponse(
        job_id=job.id,
        overall_score=match.overall_score,
        eligibility_status=match.eligibility_status,
        eligibility_reasons=match.eligibility_reasons or [],
        components=match.components or [],
        matched_skills=match.matched_skills or [],
        missing_skills=match.missing_skills or [],
        weak_skills=match.weak_skills or [],
        explanation=match.explanation,
        uncertainty_notes=match.uncertainty_notes or [],
        scoring_model_version=match.scoring_model_version,
        calculated_at=match.calculated_at,
        job=job_to_detail(db, job, match_score=match.overall_score,
                          eligibility_status=match.eligibility_status),
    )


@router.get("/matches", response_model=Page[JobBrief])
def list_matches(page: int = 1, page_size: int = 20, min_score: float = 0.0,
                 user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Page[JobBrief]:
    page = max(1, page)
    page_size = min(100, max(1, page_size))
    stmt = (
        select(JobMatch)
        .where(JobMatch.user_id == user.id, JobMatch.overall_score >= min_score)
        .order_by(JobMatch.overall_score.desc())
    )
    all_matches = db.scalars(stmt).all()
    total = len(all_matches)
    subset = all_matches[(page - 1) * page_size: page * page_size]
    items = []
    for m in subset:
        job = db.get(Job, m.job_id)
        if job is None:
            continue
        items.append(job_to_brief(db, job, match_score=m.overall_score,
                                  eligibility_status=m.eligibility_status))
    return Page[JobBrief](items=items, total=total, page=page, page_size=page_size,
                          pages=(total + page_size - 1) // page_size)


@router.get("/jobs/{job_id}/match", response_model=MatchResponse)
def get_match(job_id: int, user: User = Depends(get_current_user),
              db: Session = Depends(get_db)) -> MatchResponse:
    job = _get_owned_job(db, job_id)
    match = db.scalar(select(JobMatch).where(JobMatch.user_id == user.id, JobMatch.job_id == job.id))
    if match is None:
        match = compute_match(db, user, job, persist=True)
        db.commit()
        db.refresh(match)
    return MatchResponse(
        job_id=job.id, overall_score=match.overall_score,
        eligibility_status=match.eligibility_status,
        eligibility_reasons=match.eligibility_reasons or [], components=match.components or [],
        matched_skills=match.matched_skills or [], missing_skills=match.missing_skills or [],
        weak_skills=match.weak_skills or [], explanation=match.explanation,
        uncertainty_notes=match.uncertainty_notes or [],
        scoring_model_version=match.scoring_model_version, calculated_at=match.calculated_at,
        job=job_to_detail(db, job, match_score=match.overall_score,
                          eligibility_status=match.eligibility_status),
    )
