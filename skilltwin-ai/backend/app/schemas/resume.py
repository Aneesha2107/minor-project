"""Resume schemas, including the validated structured LLM output shape."""
from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field


class EducationItem(BaseModel):
    institution: str | None = None
    degree: str | None = None
    field_of_study: str | None = None
    start_year: int | None = None
    end_year: int | None = None
    grade: str | None = None
    source_excerpt: str | None = None


class ProjectItem(BaseModel):
    title: str
    description: str | None = None
    technologies: list[str] = Field(default_factory=list)
    link: str | None = None
    source_excerpt: str | None = None


class ExperienceItem(BaseModel):
    company: str | None = None
    title: str | None = None
    employment_type: str | None = None
    location: str | None = None
    description: str | None = None
    source_excerpt: str | None = None


class CertificationItem(BaseModel):
    name: str
    issuer: str | None = None
    issued_year: int | None = None
    credential_id: str | None = None
    source_excerpt: str | None = None


class ExtractedSkill(BaseModel):
    name: str
    category: str | None = None
    evidence_source: str = "RESUME"
    evidence_text: str | None = None
    confidence: float = Field(default=0.6, ge=0.0, le=1.0)


class ExtractedResume(BaseModel):
    """The validated structure produced by the resume parser/AI layer."""

    summary: str | None = None
    education: list[EducationItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    experience: list[ExperienceItem] = Field(default_factory=list)
    certifications: list[CertificationItem] = Field(default_factory=list)
    skills: list[ExtractedSkill] = Field(default_factory=list)
    contact_email: str | None = None
    contact_phone: str | None = None
    used_mock_ai: bool = False
    warnings: list[str] = Field(default_factory=list)


class ResumePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_filename: str
    content_type: str
    size_bytes: int
    extraction_status: str
    extraction_error: str | None
    parser: str | None
    ai_provider: str | None
    used_mock_ai: bool
    is_active: bool
    reviewed_at: dt.datetime | None
    created_at: dt.datetime


class ResumeDetail(ResumePublic):
    extracted: dict | None


class SkillEvidencePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    skill_id: int
    source_type: str
    source_ref: str | None
    excerpt: str | None
    confidence: float
    created_at: dt.datetime
