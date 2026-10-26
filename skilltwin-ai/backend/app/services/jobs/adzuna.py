"""Adzuna job-source adapter.

Implements the Adzuna search endpoint as documented at
https://developer.adzuna.com/docs/search :

``GET https://api.adzuna.com/v1/api/jobs/{country}/search/{page}`` with the
obligatory ``app_id`` and ``app_key`` parameters. Both credentials are required
for the adapter to be considered configured. When they are absent the adapter
reports a configuration status and raises ``JobSourceConfigError`` rather than
returning any fabricated data.

Important limitations we surface honestly:

* Adzuna returns only a *snippet* of the job description, not the full text.
* A successful response does not prove a vacancy is still open, so listings are
  ingested as ``OPEN_UNVERIFIED`` with ``SOURCE_REPORTED`` verification.
"""
from __future__ import annotations

import datetime as dt

import httpx

from app.core.config import settings
from app.services.jobs.base import (
    FetchResult,
    JobSource,
    JobSourceConfigError,
    NormalizedJob,
)

_CURRENCY_BY_COUNTRY = {
    "gb": "GBP", "us": "USD", "in": "INR", "au": "AUD", "ca": "CAD",
    "de": "EUR", "fr": "EUR", "nl": "EUR", "at": "EUR", "sg": "SGD",
    "za": "ZAR", "br": "BRL", "mx": "MXN", "pl": "PLN", "it": "EUR", "es": "EUR",
}


def _parse_dt(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    try:
        cleaned = value.replace("Z", "+00:00")
        parsed = dt.datetime.fromisoformat(cleaned)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed
    except ValueError:
        return None


class AdzunaJobSource(JobSource):
    key = "adzuna"
    name = "Adzuna"
    provider_type = "adzuna"
    is_demo = False
    requires_credentials = True
    attribution = "Job data provided by Adzuna (https://www.adzuna.com)."
    terms_url = "https://developer.adzuna.com/docs/terms_of_service"

    def __init__(self, app_id: str | None = None, app_key: str | None = None,
                 country: str | None = None) -> None:
        self.app_id = app_id if app_id is not None else settings.adzuna_app_id
        self.app_key = app_key if app_key is not None else settings.adzuna_app_key
        self.country = (country or settings.adzuna_country or "in").lower()

    def is_configured(self) -> bool:
        return bool(self.app_id and self.app_key)

    def config_status(self) -> str:
        if not self.app_id and not self.app_key:
            return "Not configured: set ADZUNA_APP_ID and ADZUNA_APP_KEY to enable live listings."
        if not self.app_id:
            return "Not configured: ADZUNA_APP_ID is missing."
        if not self.app_key:
            return "Not configured: ADZUNA_APP_KEY is missing."
        return f"Configured for country '{self.country}'."

    def fetch(self, *, query: str | None = None, location: str | None = None,
              limit: int = 50) -> FetchResult:
        if not self.is_configured():
            raise JobSourceConfigError(self.config_status())

        results_per_page = min(50, max(1, limit))
        url = f"https://api.adzuna.com/v1/api/jobs/{self.country}/search/1"
        params = {
            "app_id": self.app_id,
            "app_key": self.app_key,
            "results_per_page": results_per_page,
            "content-type": "application/json",
            "sort_by": "date",
        }
        if query:
            params["what"] = query
        if location:
            params["where"] = location

        with httpx.Client(timeout=30) as client:
            resp = client.get(url, params=params)
        if resp.status_code in (401, 403):
            raise JobSourceConfigError("Adzuna rejected the credentials (401/403).")
        if resp.status_code >= 400:
            raise RuntimeError(f"Adzuna returned HTTP {resp.status_code}")

        payload = resp.json()
        raw_results = payload.get("results", [])
        jobs = [self._normalize(item) for item in raw_results]
        return FetchResult(
            jobs=jobs,
            fetched=len(jobs),
            raw_total=payload.get("count"),
            notes="Descriptions are snippets provided by Adzuna.",
        )

    def _normalize(self, item: dict) -> NormalizedJob:
        title = str(item.get("title", "")).strip()
        company = (item.get("company") or {}).get("display_name") or "Unknown company"
        location_block = item.get("location") or {}
        area = location_block.get("area") or []
        display = location_block.get("display_name")
        description = item.get("description") or ""

        city = area[-1] if area else None
        state = area[-2] if len(area) >= 2 else None
        country = area[0] if area else self.country.upper()

        contract_time = (item.get("contract_time") or "").lower()
        contract_type = (item.get("contract_type") or "").lower()
        employment_type = "UNKNOWN"
        if contract_time == "full_time":
            employment_type = "FULL_TIME"
        elif contract_time == "part_time":
            employment_type = "PART_TIME"
        elif "contract" in contract_type:
            employment_type = "CONTRACT"

        title_lower = title.lower()
        is_internship = "intern" in title_lower or "trainee" in title_lower

        work_mode = "UNKNOWN"
        combined = f"{title} {display or ''} {description}".lower()
        if "remote" in combined or "work from home" in combined:
            work_mode = "REMOTE"
        elif "hybrid" in combined:
            work_mode = "HYBRID"
        elif "on-site" in combined or "onsite" in combined:
            work_mode = "ONSITE"

        currency = _CURRENCY_BY_COUNTRY.get(self.country, None)

        return NormalizedJob(
            external_id=str(item.get("id", "")),
            title=title,
            company_name=str(company),
            description=description,
            location=display,
            city=city,
            state=state,
            country=str(country),
            work_mode=work_mode,
            employment_type=employment_type,
            is_internship=is_internship,
            is_entry_level="junior" in title_lower or "fresher" in title_lower or "graduate" in title_lower,
            salary_min=item.get("salary_min"),
            salary_max=item.get("salary_max"),
            salary_currency=currency,
            salary_period="YEAR",
            posted_at=_parse_dt(item.get("created")),
            source_url=item.get("redirect_url"),
            apply_url=item.get("redirect_url"),
            is_demo=False,
            verification_status="SOURCE_REPORTED",
            status="OPEN_UNVERIFIED",
            extra={
                "category": (item.get("category") or {}).get("label"),
                "contract_type": contract_type,
                "adzuna_description_is_snippet": True,
            },
        )
