"""Administrator endpoints: source status, sync control, ingestion logs, metrics."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.core.config import settings
from app.db.session import get_db
from app.models.career import AuditEvent
from app.models.job import Job, JobSource, JobSyncLog
from app.models.user import User
from app.schemas.assessment import AuditEventPublic
from app.schemas.job import AdminOverview, JobSourcePublic, JobSyncLogPublic
from app.services.jobs.factory import ensure_source_rows
from app.services.jobs.ingest import sync_source

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/overview", response_model=AdminOverview)
def overview(_admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> AdminOverview:
    ensure_source_rows(db)
    sources = db.scalars(select(JobSource)).all()
    syncs = db.scalars(select(JobSyncLog).order_by(JobSyncLog.started_at.desc()).limit(20)).all()
    total_jobs = db.scalar(select(func.count(Job.id))) or 0
    demo_jobs = db.scalar(select(func.count(Job.id)).where(Job.is_demo.is_(True))) or 0
    total_users = db.scalar(select(func.count(User.id))) or 0
    return AdminOverview(
        sources=[JobSourcePublic.model_validate(s) for s in sources],
        recent_syncs=[JobSyncLogPublic.model_validate(s) for s in syncs],
        total_jobs=total_jobs,
        demo_jobs=demo_jobs,
        live_jobs=total_jobs - demo_jobs,
        total_users=total_users,
        config=settings.public_summary(),
    )


@router.get("/sources", response_model=list[JobSourcePublic])
def list_sources(_admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> list[JobSourcePublic]:
    ensure_source_rows(db)
    rows = db.scalars(select(JobSource)).all()
    return [JobSourcePublic.model_validate(s) for s in rows]


@router.post("/sources/{source_key}/sync", response_model=JobSyncLogPublic)
def trigger_sync(source_key: str, _admin: User = Depends(require_admin),
                 db: Session = Depends(get_db)) -> JobSyncLogPublic:
    ensure_source_rows(db)
    if db.scalar(select(JobSource).where(JobSource.key == source_key)) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown job source.")
    log = sync_source(db, source_key)
    db.add(AuditEvent(actor_user_id=_admin.id, action="job_source.sync",
                      target_type="job_source", target_id=source_key,
                      detail={"status": log.status, "imported": log.imported}))
    db.commit()
    db.refresh(log)
    return JobSyncLogPublic.model_validate(log)


@router.get("/sync-logs", response_model=list[JobSyncLogPublic])
def sync_logs(source_key: str | None = None, limit: int = 50,
              _admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> list[JobSyncLogPublic]:
    stmt = select(JobSyncLog).order_by(JobSyncLog.started_at.desc()).limit(min(200, max(1, limit)))
    if source_key:
        source = db.scalar(select(JobSource).where(JobSource.key == source_key))
        if source:
            stmt = stmt.where(JobSyncLog.source_id == source.id)
    rows = db.scalars(stmt).all()
    return [JobSyncLogPublic.model_validate(s) for s in rows]


@router.get("/audit-events", response_model=list[AuditEventPublic])
def audit_events(limit: int = 50, _admin: User = Depends(require_admin),
                 db: Session = Depends(get_db)) -> list[AuditEventPublic]:
    rows = db.scalars(
        select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(min(200, max(1, limit)))
    ).all()
    return [AuditEventPublic.model_validate(r) for r in rows]
