"""Authentication and user schemas."""
from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.models.enums import EmploymentType, UserRole, WorkMode

PASSWORD_MIN = 8


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=PASSWORD_MIN, max_length=128)
    full_name: str = Field(min_length=1, max_length=200)

    @field_validator("password")
    @classmethod
    def _password_strength(cls, v: str) -> str:
        if v.strip() != v:
            raise ValueError("Password must not start or end with whitespace")
        if not any(c.isdigit() for c in v) or not any(c.isalpha() for c in v):
            raise ValueError("Password must contain both letters and numbers")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str | None
    role: UserRole
    onboarding_completed: bool
    created_at: dt.datetime


class AuthResponse(BaseModel):
    user: UserPublic
    onboarding_required: bool


class ProfileUpdate(BaseModel):
    display_name: str | None = Field(default=None, max_length=200)
    degree: str | None = Field(default=None, max_length=200)
    institution: str | None = Field(default=None, max_length=250)
    graduation_year: int | None = Field(default=None, ge=1990, le=2040)
    experience_years: float | None = Field(default=None, ge=0, le=60)
    bio: str | None = Field(default=None, max_length=4000)
    target_roles: list[str] | None = None
    preferred_cities: list[str] | None = None
    preferred_states: list[str] | None = None
    preferred_country: str | None = Field(default=None, max_length=80)
    work_mode: WorkMode | None = None
    employment_preference: EmploymentType | None = None
    expected_salary_min: int | None = Field(default=None, ge=0)
    expected_salary_max: int | None = Field(default=None, ge=0)
    salary_currency: str | None = Field(default=None, max_length=8)
    available_from: dt.date | None = None
    mark_onboarding_complete: bool = False


class ProfilePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    display_name: str | None
    degree: str | None
    institution: str | None
    graduation_year: int | None
    experience_years: float | None
    bio: str | None
    target_roles: list[str] = []
    preferred_cities: list[str] = []
    preferred_states: list[str] = []
    preferred_country: str | None
    work_mode: WorkMode
    employment_preference: str | None
    expected_salary_min: int | None
    expected_salary_max: int | None
    salary_currency: str | None
    available_from: dt.date | None
    profile_completeness: int


class MeResponse(BaseModel):
    user: UserPublic
    profile: ProfilePublic | None


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=PASSWORD_MIN, max_length=128)


class AccountDeleteRequest(BaseModel):
    password: str
    confirm: bool = False
