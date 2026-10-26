"""Career-growth recommendation endpoints."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.career import LearningRecommendation
from app.models.enums import RecommendationStatus
from app.models.user import User
from app.schemas.assessment import RecommendationPublic, RecommendationStatusUpdate
from app.services.matching.engine import recalculate_for_user
from app.services.recommendations.engine import generate_recommendations

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.get("", response_model=list[RecommendationPublic])
def list_recommendations(refresh: bool = False, user: User = Depends(get_current_user),
                         db: Session = Depends(get_db)) -> list[RecommendationPublic]:
    rows = db.scalars(
        select(LearningRecommendation)
        .where(LearningRecommendation.user_id == user.id)
        .order_by(LearningRecommendation.priority_score.desc())
    ).all()
    if refresh or not rows:
        recalculate_for_user(db, user, limit=200)
        rows = generate_recommendations(db, user)
        rows = sorted(rows, key=lambda r: r.priority_score, reverse=True)
    return [RecommendationPublic.model_validate(r) for r in rows]


@router.patch("/{recommendation_id}", response_model=RecommendationPublic)
def update_recommendation(recommendation_id: int, payload: RecommendationStatusUpdate,
                          user: User = Depends(get_current_user),
                          db: Session = Depends(get_db)) -> RecommendationPublic:
    row = db.get(LearningRecommendation, recommendation_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found.")
    row.status = payload.status.value
    if payload.status == RecommendationStatus.COMPLETED:
        row.completed_at = dt.datetime.now(dt.timezone.utc)
    db.commit()
    db.refresh(row)
    return RecommendationPublic.model_validate(row)
