"""Job-source registry and DB synchronisation of source rows."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.job import JobSource
from app.services.jobs.adzuna import AdzunaJobSource
from app.services.jobs.base import JobSource as JobSourceBase
from app.services.jobs.mock import MockJobSource

_REGISTRY: dict[str, type[JobSourceBase]] = {
    "mock": MockJobSource,
    "adzuna": AdzunaJobSource,
}


def get_source(key: str) -> JobSourceBase:
    cls = _REGISTRY.get(key.lower())
    if cls is None:
        raise KeyError(f"Unknown job source '{key}'")
    return cls()


def enabled_sources() -> list[JobSourceBase]:
    return [get_source(k) for k in settings.enabled_job_providers if k in _REGISTRY]


def all_source_classes() -> dict[str, type[JobSourceBase]]:
    return dict(_REGISTRY)


def ensure_source_rows(db: Session) -> None:
    """Create/refresh the DB rows describing each known source."""
    existing = {s.key: s for s in db.scalars(select(JobSource)).all()}
    for key, cls in _REGISTRY.items():
        instance = cls()
        row = existing.get(key)
        if row is None:
            row = JobSource(key=key, name=instance.name, provider_type=instance.provider_type)
            db.add(row)
        row.name = instance.name
        row.provider_type = instance.provider_type
        row.is_demo = instance.is_demo
        row.requires_credentials = instance.requires_credentials
        row.is_configured = instance.is_configured()
        row.config_status = instance.config_status()
        row.attribution = instance.attribution
        row.terms_url = instance.terms_url
        row.is_enabled = key in settings.enabled_job_providers
    db.commit()
