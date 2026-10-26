"""Common job-source interface.

Provider adapters must return ``NormalizedJob`` objects (or raise a
``JobSourceConfigError``). They must NEVER invent listings: when credentials are
missing the adapter reports an explicit configuration status instead of
returning fabricated data.
"""
from __future__ import annotations

import abc
import datetime as dt
from dataclasses import dataclass, field


class JobSourceConfigError(RuntimeError):
    """Raised when a provider is not usable (missing/无效 credentials)."""


@dataclass
class NormalizedJob:
    external_id: str
    title: str
    company_name: str
    description: str | None = None
    location: str | None = None
    city: str | None = None
    state: str | None = None
    country: str | None = None
    work_mode: str = "UNKNOWN"
    employment_type: str = "UNKNOWN"
    is_internship: bool = False
    is_entry_level: bool | None = None
    experience_min_years: float | None = None
    experience_max_years: float | None = None
    required_degree: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    salary_period: str | None = None
    posted_at: dt.datetime | None = None
    application_deadline: dt.datetime | None = None
    source_url: str | None = None
    apply_url: str | None = None
    is_demo: bool = False
    verification_status: str = "SOURCE_REPORTED"
    status: str = "OPEN_UNVERIFIED"
    extra: dict = field(default_factory=dict)


@dataclass
class SourceStatus:
    key: str
    name: str
    provider_type: str
    is_demo: bool
    requires_credentials: bool
    is_configured: bool
    config_status: str
    attribution: str | None = None
    terms_url: str | None = None


@dataclass
class FetchResult:
    jobs: list[NormalizedJob]
    fetched: int
    raw_total: int | None = None
    notes: str | None = None


class JobSource(abc.ABC):
    key: str = "base"
    name: str = "Base"
    provider_type: str = "base"
    is_demo: bool = False
    requires_credentials: bool = False
    attribution: str | None = None
    terms_url: str | None = None

    @abc.abstractmethod
    def is_configured(self) -> bool:
        """Return True only if this source is ready to fetch live data."""

    @abc.abstractmethod
    def config_status(self) -> str:
        """Human-readable configuration status (never contains secrets)."""

    @abc.abstractmethod
    def fetch(self, *, query: str | None = None, location: str | None = None,
              limit: int = 50) -> FetchResult:
        """Fetch and normalise listings.

        Raises ``JobSourceConfigError`` if not configured. Returns only real
        listings otherwise.
        """

    def status(self) -> SourceStatus:
        return SourceStatus(
            key=self.key,
            name=self.name,
            provider_type=self.provider_type,
            is_demo=self.is_demo,
            requires_credentials=self.requires_credentials,
            is_configured=self.is_configured(),
            config_status=self.config_status(),
            attribution=self.attribution,
            terms_url=self.terms_url,
        )
