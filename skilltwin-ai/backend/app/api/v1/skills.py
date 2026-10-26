"""Skill catalogue and Skill Twin endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.enums import EvidenceSource
from app.models.resume import SkillEvidenceItem
from app.models.skill import Skill, SkillCategory
from app.models.user import User
from app.schemas.skill import (
    SkillCategoryPublic,
    SkillClaimCreate,
    SkillEvidenceCreate,
    SkillPublic,
    SkillTwinResponse,
)
from app.services.skills.skill_service import resolve_skill
from app.services.skills.twin import build_skill_twin, recompute_skill

router = APIRouter(tags=["skills"])


@router.get("/skills", response_model=list[SkillPublic])
def list_skills(db: Session = Depends(get_db)) -> list[SkillPublic]:
    rows = db.scalars(select(Skill).order_by(Skill.name)).all()
    return [SkillPublic.model_validate(r) for r in rows]


@router.get("/skills/categories", response_model=list[SkillCategoryPublic])
def list_categories(db: Session = Depends(get_db)) -> list[SkillCategoryPublic]:
    rows = db.scalars(select(SkillCategory).order_by(SkillCategory.name)).all()
    return [SkillCategoryPublic.model_validate(r) for r in rows]


@router.get("/skill-twin", response_model=SkillTwinResponse)
def get_skill_twin(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> SkillTwinResponse:
    return build_skill_twin(db, user.id)


@router.post("/skills/claim", status_code=status.HTTP_201_CREATED)
def claim_skill(payload: SkillClaimCreate, user: User = Depends(get_current_user),
                db: Session = Depends(get_db)) -> dict:
    skill = resolve_skill(db, payload.skill_name, create_if_unknown=True)
    if skill is None:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unrecognised skill name.")
    from app.services.skills.twin import get_or_create_evidence

    row = get_or_create_evidence(db, user.id, skill.id)
    if payload.proficiency is not None:
        row.self_reported_proficiency = payload.proficiency
    db.add(
        SkillEvidenceItem(
            user_id=user.id, skill_id=skill.id,
            source_type=EvidenceSource.SELF_REPORTED.value,
            source_ref="self", excerpt="Self-reported skill.", confidence=0.3,
        )
    )
    db.commit()
    recompute_skill(db, user.id, skill.id)
    db.commit()
    return {"skill_id": skill.id, "name": skill.name, "message": "Skill added to your Skill Twin."}


@router.post("/skills/{skill_id}/evidence", status_code=status.HTTP_201_CREATED)
def add_evidence(skill_id: int, payload: SkillEvidenceCreate, user: User = Depends(get_current_user),
                 db: Session = Depends(get_db)) -> dict:
    skill = db.get(Skill, skill_id)
    if skill is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Skill not found.")
    db.add(
        SkillEvidenceItem(
            user_id=user.id, skill_id=skill.id,
            source_type=payload.source_type, source_ref="manual",
            excerpt=payload.excerpt, confidence=payload.confidence,
        )
    )
    db.commit()
    recompute_skill(db, user.id, skill.id)
    db.commit()
    return {"message": "Evidence recorded."}


@router.get("/skills/{skill_id}/evidence")
def list_evidence(skill_id: int, user: User = Depends(get_current_user),
                  db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(
        select(SkillEvidenceItem)
        .where(SkillEvidenceItem.user_id == user.id, SkillEvidenceItem.skill_id == skill_id)
        .order_by(SkillEvidenceItem.created_at.desc())
    ).all()
    return [
        {
            "id": r.id,
            "source_type": r.source_type,
            "source_ref": r.source_ref,
            "excerpt": r.excerpt,
            "confidence": r.confidence,
            "created_at": r.created_at,
        }
        for r in rows
    ]
