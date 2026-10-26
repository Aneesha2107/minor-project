"""User account and student profile models."""
from __future__ import annotations

import datetime as dt

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import UserRole, WorkMode
from app.models.mixins import TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(20), default=UserRole.STUDENT.value, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_login_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    deletion_requested_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))

    profile: Mapped["StudentProfile | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    resumes: Mapped[list["Resume"]] = relationship(  # noqa: F821
        back_populates="user", cascade="all, delete-orphan"
    )
    skill_evidence: Mapped[list["StudentSkillEvidence"]] = relationship(  # noqa: F821
        back_populates="user", cascade="all, delete-orphan"
    )


class StudentProfile(Base, TimestampMixin):
    __tablename__ = "student_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )

    display_name: Mapped[str | None] = mapped_column(String(200))
    degree: Mapped[str | None] = mapped_column(String(200))
    institution: Mapped[str | None] = mapped_column(String(250))
    graduation_year: Mapped[int | None] = mapped_column(Integer)
    experience_years: Mapped[float | None] = mapped_column(Float)
    bio: Mapped[str | None] = mapped_column(Text)

    # Comma separated simple lists keep the MVP schema approachable while the
    # normalised relational tables (projects/experience/etc.) hold detail.
    target_roles: Mapped[str | None] = mapped_column(Text)
    preferred_cities: Mapped[str | None] = mapped_column(Text)
    preferred_states: Mapped[str | None] = mapped_column(Text)
    preferred_country: Mapped[str | None] = mapped_column(String(80), default="India")
    work_mode: Mapped[str] = mapped_column(String(20), default=WorkMode.UNKNOWN.value)
    employment_preference: Mapped[str | None] = mapped_column(String(20))

    expected_salary_min: Mapped[int | None] = mapped_column(Integer)
    expected_salary_max: Mapped[int | None] = mapped_column(Integer)
    salary_currency: Mapped[str | None] = mapped_column(String(8), default="INR")

    available_from: Mapped[dt.date | None] = mapped_column(Date)
    profile_completeness: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    user: Mapped["User"] = relationship(back_populates="profile")
