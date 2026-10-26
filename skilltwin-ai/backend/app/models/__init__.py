"""Import all models so that Base.metadata is fully populated."""
from app.db.session import Base  # noqa: F401
from app.models.assessment import (  # noqa: F401
    Assessment,
    AssessmentAttempt,
    AssessmentQuestion,
    AssessmentResult,
)
from app.models.career import (  # noqa: F401
    Application,
    AuditEvent,
    LearningRecommendation,
    MockInterview,
    MockInterviewResponse,
    SavedJob,
)
from app.models.job import (  # noqa: F401
    Company,
    Job,
    JobMatch,
    JobRequirement,
    JobSource,
    JobSyncLog,
)
from app.models.resume import (  # noqa: F401
    Certification,
    EducationRecord,
    ExperienceRecord,
    Project,
    Resume,
    SkillEvidenceItem,
)
from app.models.skill import Skill, SkillCategory, StudentSkillEvidence  # noqa: F401
from app.models.user import StudentProfile, User  # noqa: F401

__all__ = [
    "Base",
    "User",
    "StudentProfile",
    "Resume",
    "EducationRecord",
    "Project",
    "ExperienceRecord",
    "Certification",
    "SkillEvidenceItem",
    "Skill",
    "SkillCategory",
    "StudentSkillEvidence",
    "JobSource",
    "Company",
    "Job",
    "JobRequirement",
    "JobMatch",
    "JobSyncLog",
    "Assessment",
    "AssessmentQuestion",
    "AssessmentAttempt",
    "AssessmentResult",
    "LearningRecommendation",
    "SavedJob",
    "Application",
    "MockInterview",
    "MockInterviewResponse",
    "AuditEvent",
]
