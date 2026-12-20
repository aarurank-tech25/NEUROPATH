from fastapi import APIRouter

from app.api.routes import (
    assessment,
    auth,
    dashboard,
    experiences,
    health,
    learning,
    placement,
    profile,
    recommendations,
    resumes,
    skills,
)

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(profile.router)
api_router.include_router(skills.router)
api_router.include_router(experiences.router)
api_router.include_router(assessment.router)
api_router.include_router(resumes.router)
api_router.include_router(recommendations.router)
api_router.include_router(learning.router)
api_router.include_router(placement.router)
