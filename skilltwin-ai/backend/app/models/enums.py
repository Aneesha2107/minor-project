"""Enumerations shared across models, schemas and services."""
from __future__ import annotations

import enum


class StrEnum(str, enum.Enum):
    """String enum that serialises to its value."""

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.value


class UserRole(StrEnum):
    STUDENT = "STUDENT"
    ADMIN = "ADMIN"


class EvidenceStatus(StrEnum):
    """How well a skill is supported by evidence."""

    CLAIMED = "CLAIMED"                                # self-reported only
    RESUME_SUPPORTED = "RESUME_SUPPORTED"              # appears in resume/projects
    ASSESSMENT_VERIFIED = "ASSESSMENT_VERIFIED"        # passed practical assessment
    NEEDS_REASSESSMENT = "NEEDS_REASSESSMENT"          # evidence is stale
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"    # weak/unknown


class JobStatus(StrEnum):
    OPEN_CONFIRMED = "OPEN_CONFIRMED"
    OPEN_UNVERIFIED = "OPEN_UNVERIFIED"
    CLOSED_CONFIRMED = "CLOSED_CONFIRMED"
    EXPIRED = "EXPIRED"
    STALE = "STALE"
    UNKNOWN = "UNKNOWN"


class VerificationStatus(StrEnum):
    UNVERIFIED = "UNVERIFIED"                # we have not checked anything
    SOURCE_REPORTED = "SOURCE_REPORTED"      # source listed it as active
    EMPLOYER_CONFIRMED = "EMPLOYER_CONFIRMED"  # employer confirmed (not used yet)
    SOURCE_CLOSED = "SOURCE_CLOSED"          # source reported it closed


class EmploymentType(StrEnum):
    FULL_TIME = "FULL_TIME"
    INTERNSHIP = "INTERNSHIP"
    PART_TIME = "PART_TIME"
    CONTRACT = "CONTRACT"
    UNKNOWN = "UNKNOWN"


class WorkMode(StrEnum):
    REMOTE = "REMOTE"
    HYBRID = "HYBRID"
    ONSITE = "ONSITE"
    UNKNOWN = "UNKNOWN"


class EligibilityStatus(StrEnum):
    APPEARS_ELIGIBLE = "APPEARS_ELIGIBLE"
    POSSIBLE_MISMATCH = "POSSIBLE_MISMATCH"
    INELIGIBLE_BASED_ON_STATED_REQUIREMENTS = "INELIGIBLE_BASED_ON_STATED_REQUIREMENTS"
    ELIGIBILITY_UNKNOWN = "ELIGIBILITY_UNKNOWN"


class SkillMatchLevel(StrEnum):
    DEMONSTRATED = "DEMONSTRATED"       # assessment verified
    RESUME_SUPPORTED = "RESUME_SUPPORTED"
    CLAIMED_UNVERIFIED = "CLAIMED_UNVERIFIED"
    MISSING_EVIDENCE = "MISSING_EVIDENCE"
    NOT_PRESENT = "NOT_PRESENT"


class Difficulty(StrEnum):
    BEGINNER = "BEGINNER"
    INTERMEDIATE = "INTERMEDIATE"
    ADVANCED = "ADVANCED"


class AttemptStatus(StrEnum):
    IN_PROGRESS = "IN_PROGRESS"
    SUBMITTED = "SUBMITTED"
    PASSED = "PASSED"
    FAILED = "FAILED"
    ERROR = "ERROR"


class RecommendationStatus(StrEnum):
    SUGGESTED = "SUGGESTED"
    PLANNED = "PLANNED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    DISMISSED = "DISMISSED"


class ApplicationStatus(StrEnum):
    SAVED = "SAVED"
    PLANNED = "PLANNED"
    APPLIED = "APPLIED"
    ASSESSMENT = "ASSESSMENT"
    INTERVIEW = "INTERVIEW"
    OFFER = "OFFER"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"


class SyncStatus(StrEnum):
    SUCCESS = "SUCCESS"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"


class MockInterviewStatus(StrEnum):
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"


class EvidenceSource(StrEnum):
    SELF_REPORTED = "SELF_REPORTED"
    RESUME = "RESUME"
    PROJECT = "PROJECT"
    EXPERIENCE = "EXPERIENCE"
    CERTIFICATION = "CERTIFICATION"
    ASSESSMENT = "ASSESSMENT"
    MANUAL = "MANUAL"
