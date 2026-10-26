"""Assessment, recommendation, application, interview and audit schemas."""
from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import (
    ApplicationStatus,
    AttemptStatus,
    Difficulty,
    MockInterviewStatus,
    RecommendationStatus,
)


class AssessmentQuestionPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    prompt: str | None
    comparison: str
    is_hidden: bool


class AssessmentPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    title: str
    skill_id: int
    skill_name: str | None = None
    kind: str
    difficulty: Difficulty
    task_description: str
    dataset_schema: dict | None
    hints: list[str] = Field(default_factory=list)
    time_limit_seconds: int | None
    pass_threshold: float
    order_index: int


class AssessmentDetail(AssessmentPublic):
    sample_questions: list[AssessmentQuestionPublic] = Field(default_factory=list)


class AttemptPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    assessment_id: int
    status: AttemptStatus
    score: float | None
    passed: bool | None
    execution_error: str | None
    duration_ms: int | None
    submitted_at: dt.datetime | None
    created_at: dt.datetime


class TestResultPublic(BaseModel):
    index: int
    passed: bool
    expected_columns: list[str] = []
    actual_columns: list[str] = []
    detail: str | None = None
    error: str | None = None


class SubmitResult(BaseModel):
    attempt: AttemptPublic
    score: float
    passed: bool
    test_results: list[TestResultPublic]
    feedback: str
    skill_updated: bool = False
    matches_recalculated: int = 0


class RecommendationPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    skill_id: int | None
    title: str
    kind: str
    description: str | None
    rationale: str | None
    related_job_ids: list[int] = Field(default_factory=list)
    priority_score: float
    status: RecommendationStatus
    assessment_id: int | None
    completed_at: dt.datetime | None
    created_at: dt.datetime


class RecommendationStatusUpdate(BaseModel):
    status: RecommendationStatus


class SavedJobCreate(BaseModel):
    job_id: int
    note: str | None = None


class SavedJobPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    note: str | None
    created_at: dt.datetime


class ApplicationCreate(BaseModel):
    job_id: int
    status: ApplicationStatus = ApplicationStatus.SAVED
    notes: str | None = None
    next_action_at: dt.date | None = None


class ApplicationUpdate(BaseModel):
    status: ApplicationStatus | None = None
    notes: str | None = None
    next_action_at: dt.date | None = None


class ApplicationPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_id: int
    status: ApplicationStatus
    applied_at: dt.datetime | None
    next_action_at: dt.date | None
    notes: str | None
    submitted_by_user: bool
    created_at: dt.datetime
    updated_at: dt.datetime
    job_title: str | None = None
    company_name: str | None = None
    apply_url: str | None = None
    is_demo: bool | None = None


class InterviewCreate(BaseModel):
    target_role: str = Field(min_length=2, max_length=250)
    job_id: int | None = None
    question_count: int = Field(default=5, ge=1, le=10)


class InterviewAnswer(BaseModel):
    question_index: int
    answer: str = Field(min_length=1, max_length=8000)


class InterviewResponsePublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    question_index: int
    question: str
    answer: str | None
    rubric_scores: dict | None
    feedback: str | None
    score: float | None


class InterviewPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    target_role: str
    job_id: int | None
    status: MockInterviewStatus
    questions: list[str] = Field(default_factory=list)
    used_mock_ai: bool
    overall_score: float | None
    completed_at: dt.datetime | None
    created_at: dt.datetime
    responses: list[InterviewResponsePublic] = Field(default_factory=list)


class AuditEventPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_user_id: int | None
    action: str
    target_type: str | None
    target_id: str | None
    detail: dict | None
    created_at: dt.datetime
