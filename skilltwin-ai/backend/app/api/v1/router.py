"""Aggregate all v1 routers."""
from fastapi import APIRouter

from app.api.v1 import (
    admin,
    applications,
    assessments,
    auth,
    dashboard,
    interviews,
    jobs,
    recommendations,
    resumes,
    skills,
    users,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(resumes.router)
api_router.include_router(skills.router)
api_router.include_router(jobs.router)
api_router.include_router(assessments.router)
api_router.include_router(recommendations.router)
api_router.include_router(applications.router)
api_router.include_router(interviews.router)
api_router.include_router(dashboard.router)
api_router.include_router(admin.router)
