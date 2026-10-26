"""SkillTwin AI - FastAPI application entry point."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.db.bootstrap import bootstrap
from app.tasks.scheduler import shutdown_scheduler, start_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("skilltwin")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting SkillTwin AI (env=%s, db=%s)", settings.app_env, "sqlite" if settings.is_sqlite else "postgresql")
    bootstrap()
    start_scheduler()
    yield
    shutdown_scheduler()


app = FastAPI(
    title="SkillTwin AI API",
    description=(
        "Evidence-based career intelligence platform. Measure demonstrated ability "
        "rather than assigning arbitrary LLM skill scores."
    ),
    version="0.1.0",
    lifespan=lifespan,
    openapi_tags=[
        {"name": "auth", "description": "Registration, login, sessions."},
        {"name": "users", "description": "Profile and account management."},
        {"name": "resumes", "description": "Resume upload and analysis."},
        {"name": "skills", "description": "Skill catalogue and the Skill Twin."},
        {"name": "jobs", "description": "Job discovery and matching."},
        {"name": "assessments", "description": "Practical skill assessments."},
        {"name": "recommendations", "description": "Career growth recommendations."},
        {"name": "applications", "description": "Saved jobs and application tracking."},
        {"name": "mock-interviews", "description": "Practice interviews with AI feedback."},
        {"name": "admin", "description": "Administrative operations (restricted)."},
    ],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def limit_request_size(request: Request, call_next):
    # Coarse request-size guard (uploads validated in the resume service too).
    content_length = request.headers.get("content-length")
    max_bytes = (settings.max_resume_size_mb + 1) * 1024 * 1024
    if content_length and int(content_length) > max_bytes and request.url.path.endswith("/resumes"):
        return JSONResponse(status_code=413, content={"detail": "Request body too large."})
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def validation_handler(_request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": "Validation error", "errors": exc.errors()},
    )


@app.get("/healthz", tags=["health"])
def healthz() -> dict:
    return {"status": "ok", "env": settings.app_env}


@app.get("/api/v1/config", tags=["health"])
def public_config() -> dict:
    """Non-secret configuration summary so the UI can adapt to demo mode."""
    from app.services.ai.factory import get_ai_provider

    provider = get_ai_provider()
    return {
        **settings.public_summary(),
        "ai_display_name": getattr(provider, "name", "unknown"),
        "ai_is_mock": getattr(provider, "is_mock", True),
    }


app.include_router(api_router)
