"""Canonical skill catalogue and per-student skill evidence (the Skill Twin)."""
from __future__ import annotations

import datetime as dt

from sqlalchemy import (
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
from app.models.enums import EvidenceStatus
from app.models.mixins import TimestampMixin


class SkillCategory(Base, TimestampMixin):
    __tablename__ = "skill_categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    skills: Mapped[list["Skill"]] = relationship(back_populates="category")


class Skill(Base, TimestampMixin):
    """Canonical skill definition. There is exactly one row per skill."""

    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("skill_categories.id", ondelete="SET NULL")
    )
    aliases: Mapped[str | None] = mapped_column(Text)  # comma separated
    description: Mapped[str | None] = mapped_column(Text)
    # whether a practical assessment exists for the skill
    has_assessment: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    category: Mapped["SkillCategory | None"] = relationship(back_populates="skills")


class StudentSkillEvidence(Base, TimestampMixin):
    """The current, recalculable state of one skill in a student's Skill Twin.

    This is the projected state; the immutable history lives in
    ``skill_evidence_items``, ``assessment_results`` and ``audit_events``.
    """

    __tablename__ = "student_skill_evidence"
    __table_args__ = (
        UniqueConstraint("user_id", "skill_id", name="uq_student_skill"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    skill_id: Mapped[int] = mapped_column(
        ForeignKey("skills.id", ondelete="CASCADE"), index=True, nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30), default=EvidenceStatus.CLAIMED.value, nullable=False
    )
    self_reported_proficiency: Mapped[int | None] = mapped_column(Integer)  # 1-5
    # Best assessment score (0-100) if any assessment has been passed.
    best_assessment_score: Mapped[float | None] = mapped_column(Float)
    assessments_passed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    assessments_attempted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    project_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    evidence_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # 0-1, how much supporting evidence we have (NOT proficiency).
    evidence_completeness: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    last_evidence_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    last_assessed_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user: Mapped["User"] = relationship(back_populates="skill_evidence")  # noqa: F821
    skill: Mapped["Skill"] = relationship()
