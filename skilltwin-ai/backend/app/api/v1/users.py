"""User profile, settings and account-management endpoints."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import SESSION_COOKIE, get_current_user
from app.api.serialize import _join, profile_to_public
from app.core.security import hash_password, verify_password
from app.db.session import get_db
from app.models.career import AuditEvent
from app.models.user import StudentProfile, User
from app.schemas.auth import (
    AccountDeleteRequest,
    MeResponse,
    PasswordChangeRequest,
    ProfilePublic,
    ProfileUpdate,
    UserPublic,
)

router = APIRouter(tags=["users", "profile"])


def _get_or_create_profile(db: Session, user: User) -> StudentProfile:
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if profile is None:
        profile = StudentProfile(user_id=user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def _recompute_completeness(profile: StudentProfile) -> int:
    checks = [
        bool(profile.display_name),
        bool(profile.degree),
        bool(profile.graduation_year),
        bool(profile.target_roles),
        bool(profile.preferred_cities) or profile.work_mode == "REMOTE",
        bool(profile.employment_preference),
    ]
    return int(round(sum(checks) / len(checks) * 100))


def _apply_update(db: Session, profile: StudentProfile, payload: ProfileUpdate) -> StudentProfile:
    data = payload.model_dump(exclude_unset=True)
    list_fields = {"target_roles", "preferred_cities", "preferred_states"}
    for field, value in data.items():
        if field == "mark_onboarding_complete":
            continue
        if field in list_fields:
            setattr(profile, field, _join(value))
        elif hasattr(profile, field):
            setattr(profile, field, value)
    profile.profile_completeness = _recompute_completeness(profile)
    db.flush()
    return profile


@router.get("/users/me", response_model=MeResponse)
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> MeResponse:
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    return MeResponse(
        user=UserPublic.model_validate(user),
        profile=profile_to_public(profile) if profile else None,
    )


@router.patch("/users/me", response_model=MeResponse)
def update_me(payload: ProfileUpdate, user: User = Depends(get_current_user),
              db: Session = Depends(get_db)) -> MeResponse:
    profile = _get_or_create_profile(db, user)
    _apply_update(db, profile, payload)
    if payload.mark_onboarding_complete:
        user.onboarding_completed = True
    db.commit()
    db.refresh(profile)
    db.refresh(user)
    return MeResponse(
        user=UserPublic.model_validate(user),
        profile=profile_to_public(profile),
    )


@router.get("/profile", response_model=ProfilePublic)
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ProfilePublic:
    profile = _get_or_create_profile(db, user)
    return profile_to_public(profile)


@router.patch("/profile", response_model=ProfilePublic)
def update_profile(payload: ProfileUpdate, user: User = Depends(get_current_user),
                   db: Session = Depends(get_db)) -> ProfilePublic:
    profile = _get_or_create_profile(db, user)
    _apply_update(db, profile, payload)
    db.commit()
    db.refresh(profile)
    return profile_to_public(profile)


@router.post("/users/me/password", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def change_password(payload: PasswordChangeRequest, user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)) -> Response:
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    user.password_hash = hash_password(payload.new_password)
    db.add(AuditEvent(actor_user_id=user.id, action="user.password_changed", target_type="user", target_id=str(user.id)))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/users/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(payload: AccountDeleteRequest,
                   user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> Response:
    if not payload.confirm:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Confirmation is required.")
    if not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password is incorrect.")

    db.add(AuditEvent(actor_user_id=None, action="user.deleted", target_type="user", target_id=str(user.id)))
    db.delete(user)  # cascades to profile, resumes, evidence, applications, etc.
    db.commit()
    resp = Response(status_code=status.HTTP_204_NO_CONTENT)
    resp.delete_cookie(SESSION_COOKIE, path="/")
    return resp
