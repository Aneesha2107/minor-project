"""Saved-jobs and application-tracker endpoints."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.career import Application, SavedJob
from app.models.job import Company, Job
from app.models.user import User
from app.schemas.assessment import (
    ApplicationCreate,
    ApplicationPublic,
    ApplicationUpdate,
    SavedJobCreate,
    SavedJobPublic,
)

router = APIRouter(tags=["applications"])


def _app_public(db: Session, app: Application) -> ApplicationPublic:
    job = db.get(Job, app.job_id)
    company_name = None
    if job and job.company_id:
        company = db.get(Company, job.company_id)
        company_name = company.name if company else None
    return ApplicationPublic(
        id=app.id, job_id=app.job_id, status=app.status, applied_at=app.applied_at,
        next_action_at=app.next_action_at, notes=app.notes,
        submitted_by_user=app.submitted_by_user, created_at=app.created_at,
        updated_at=app.updated_at, job_title=job.title if job else None,
        company_name=company_name, apply_url=job.apply_url if job else None,
        is_demo=job.is_demo if job else None,
    )


@router.post("/saved-jobs", response_model=SavedJobPublic, status_code=status.HTTP_201_CREATED)
def save_job(payload: SavedJobCreate, user: User = Depends(get_current_user),
             db: Session = Depends(get_db)) -> SavedJobPublic:
    if db.get(Job, payload.job_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    existing = db.scalar(
        select(SavedJob).where(SavedJob.user_id == user.id, SavedJob.job_id == payload.job_id)
    )
    if existing is None:
        existing = SavedJob(user_id=user.id, job_id=payload.job_id, note=payload.note)
        db.add(existing)
        db.commit()
        db.refresh(existing)
    return SavedJobPublic.model_validate(existing)


@router.get("/saved-jobs", response_model=list[SavedJobPublic])
def list_saved(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[SavedJobPublic]:
    rows = db.scalars(
        select(SavedJob).where(SavedJob.user_id == user.id).order_by(SavedJob.created_at.desc())
    ).all()
    return [SavedJobPublic.model_validate(r) for r in rows]


@router.delete("/saved-jobs/{saved_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_saved(saved_id: int, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)) -> Response:
    row = db.get(SavedJob, saved_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Saved job not found.")
    db.delete(row)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/applications", response_model=ApplicationPublic, status_code=status.HTTP_201_CREATED)
def create_application(payload: ApplicationCreate, user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)) -> ApplicationPublic:
    if db.get(Job, payload.job_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    existing = db.scalar(
        select(Application).where(Application.user_id == user.id, Application.job_id == payload.job_id)
    )
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="You are already tracking this job.")
    app = Application(
        user_id=user.id, job_id=payload.job_id, status=payload.status.value,
        notes=payload.notes, next_action_at=payload.next_action_at,
        applied_at=dt.datetime.now(dt.timezone.utc) if payload.status.value == "APPLIED" else None,
        submitted_by_user=False,
    )
    db.add(app)
    db.commit()
    db.refresh(app)
    return _app_public(db, app)


@router.get("/applications", response_model=list[ApplicationPublic])
def list_applications(user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)) -> list[ApplicationPublic]:
    rows = db.scalars(
        select(Application).where(Application.user_id == user.id).order_by(Application.updated_at.desc())
    ).all()
    return [_app_public(db, a) for a in rows]


@router.patch("/applications/{application_id}", response_model=ApplicationPublic)
def update_application(application_id: int, payload: ApplicationUpdate,
                       user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)) -> ApplicationPublic:
    app = db.get(Application, application_id)
    if app is None or app.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    if payload.status is not None:
        app.status = payload.status.value
        if payload.status.value == "APPLIED" and app.applied_at is None:
            app.applied_at = dt.datetime.now(dt.timezone.utc)
    if payload.notes is not None:
        app.notes = payload.notes
    if payload.next_action_at is not None:
        app.next_action_at = payload.next_action_at
    db.commit()
    db.refresh(app)
    return _app_public(db, app)


@router.delete("/applications/{application_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_application(application_id: int, user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)) -> Response:
    app = db.get(Application, application_id)
    if app is None or app.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    db.delete(app)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
