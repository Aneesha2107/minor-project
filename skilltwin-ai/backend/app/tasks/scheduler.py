"""Background job-listing refresh scheduler.

Uses APScheduler so refreshing does not depend on a browser being open. The
scheduler is disabled by default (``ENABLE_SCHEDULER=false``) so that running
multiple web workers does not result in duplicated refreshes; enable it on a
single dedicated worker/scheduler process, or run ``python -m app.tasks.refresh``.
"""
from __future__ import annotations

import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import settings
from app.db.session import SessionLocal
from app.services.jobs.factory import ensure_source_rows, enabled_sources
from app.services.jobs.ingest import sync_source

logger = logging.getLogger("skilltwin.scheduler")

_scheduler: BackgroundScheduler | None = None


def refresh_all_sources() -> list[dict]:
    """Synchronise every enabled job source. Returns a per-source summary."""
    db = SessionLocal()
    results = []
    try:
        ensure_source_rows(db)
        for source in enabled_sources():
            log = sync_source(db, source.key)
            results.append({"source": source.key, "status": log.status, "imported": log.imported})
            logger.info("Refreshed source %s: %s (%d imported)", source.key, log.status, log.imported)
    finally:
        db.close()
    return results


def start_scheduler() -> BackgroundScheduler | None:
    global _scheduler
    if not settings.enable_scheduler:
        logger.info("Scheduler disabled (ENABLE_SCHEDULER=false).")
        return None
    if _scheduler is not None:
        return _scheduler
    interval_hours = settings.job_refresh_interval_hours
    _scheduler = BackgroundScheduler(daemon=True)
    _scheduler.add_job(
        refresh_all_sources,
        "interval",
        hours=interval_hours,
        id="refresh_jobs",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    _scheduler.start()
    logger.info("Job refresh scheduler started (every %dh).", interval_hours)
    return _scheduler


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
