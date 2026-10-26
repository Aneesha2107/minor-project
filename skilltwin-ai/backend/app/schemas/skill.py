"""Skill catalogue and Skill Twin schemas."""
from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import EvidenceStatus


class SkillPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str
    category_id: int | None
    has_assessment: bool


class SkillCategoryPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None


class SkillTwinSkill(BaseModel):
    skill_id: int
    slug: str
    name: str
    category: str | None
    status: EvidenceStatus
    self_reported_proficiency: int | None
    best_assessment_score: float | None
    assessments_passed: int
    assessments_attempted: int
    project_count: int
    evidence_count: int
    evidence_completeness: float
    last_evidence_at: dt.datetime | None
    last_assessed_at: dt.datetime | None
    has_assessment: bool
    suggested_assessment_id: int | None = None
    evidence: list["SkillEvidencePublicLite"] = Field(default_factory=list)
    updated_at: dt.datetime | None = None


class SkillEvidencePublicLite(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_type: str
    source_ref: str | None
    excerpt: str | None
    confidence: float
    created_at: dt.datetime


class SkillTwinSummary(BaseModel):
    total_skills: int
    by_status: dict[str, int]
    verified_count: int
    resume_supported_count: int
    claimed_only_count: int
    evidence_coverage: float


class SkillTwinResponse(BaseModel):
    summary: SkillTwinSummary
    skills: list[SkillTwinSkill]
    categories: list[str] = Field(default_factory=list)


class SkillClaimCreate(BaseModel):
    skill_name: str
    proficiency: int | None = Field(default=None, ge=1, le=5)


class SkillEvidenceCreate(BaseModel):
    source_type: str = "MANUAL"
    excerpt: str | None = None
    confidence: float = Field(default=0.5, ge=0, le=1)
