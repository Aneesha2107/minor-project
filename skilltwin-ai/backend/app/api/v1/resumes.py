"""Resume upload, analysis and correction endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.serialize import profile_to_public
from app.db.session import get_db
from app.models.career import AuditEvent
from app.models.resume import Resume
from app.models.user import StudentProfile, User
from app.schemas.auth import ProfilePublic
from app.schemas.resume import ExtractedResume, ResumeDetail, ResumePublic
from app.services.resumes import service as resume_service
from app.services.resumes.parser import ResumeValidationError, validate_resume
from app.services.skills.twin import recompute_user

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("", response_model=ResumeDetail, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeDetail:
    data = await file.read()
    try:
        validated = validate_resume(file.filename or "", file.content_type or "", data)
    except ResumeValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    try:
        resume = resume_service.process_upload(db, user, validated)
    except ResumeValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Resume analysis failed: {exc}",
        ) from exc

    db.add(AuditEvent(actor_user_id=user.id, action="resume.uploaded", target_type="resume", target_id=str(resume.id)))
    db.commit()

    # Auto-fill profile basics from the extraction when fields are empty.
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if profile and profile.profile_completeness < 100:
        db.commit()
    return ResumeDetail.model_validate(resume)


@router.get("", response_model=list[ResumePublic])
def list_resumes(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[ResumePublic]:
    rows = db.scalars(
        select(Resume).where(Resume.user_id == user.id).order_by(Resume.created_at.desc())
    ).all()
    return [ResumePublic.model_validate(r) for r in rows]


@router.get("/{resume_id}", response_model=ResumeDetail)
def get_resume(resume_id: int, user: User = Depends(get_current_user),
               db: Session = Depends(get_db)) -> ResumeDetail:
    resume = db.get(Resume, resume_id)
    if resume is None or resume.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return ResumeDetail.model_validate(resume)


@router.patch("/{resume_id}", response_model=ResumeDetail)
def edit_resume(resume_id: int, payload: ExtractedResume, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)) -> ResumeDetail:
    resume = db.get(Resume, resume_id)
    if resume is None or resume.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    resume = resume_service.apply_manual_edits(db, user, resume, payload)
    db.add(AuditEvent(actor_user_id=user.id, action="resume.edited", target_type="resume", target_id=str(resume.id)))
    db.commit()
    return ResumeDetail.model_validate(resume)


@router.post("/{resume_id}/recompute", response_model=ProfilePublic)
def recompute(resume_id: int, user: User = Depends(get_current_user),
              db: Session = Depends(get_db)) -> ProfilePublic:
    resume = db.get(Resume, resume_id)
    if resume is None or resume.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    recompute_user(db, user.id)
    profile = db.scalar(select(StudentProfile).where(StudentProfile.user_id == user.id))
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")
    return profile_to_public(profile)


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_resume(resume_id: int, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)) -> Response:
    resume = db.get(Resume, resume_id)
    if resume is None or resume.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    db.delete(resume)
    db.add(AuditEvent(actor_user_id=user.id, action="resume.deleted", target_type="resume", target_id=str(resume_id)))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
