"""Main API v1 router aggregating all module endpoints."""

from fastapi import APIRouter

from app.api import (
    admin,
    analyses,
    auth,
    cases,
    documents,
    drafts,
    exports,
    facts,
    health,
    legal_sources,
    timeline,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(admin.router)
api_router.include_router(cases.router)
api_router.include_router(documents.router)
api_router.include_router(facts.router)
api_router.include_router(timeline.router)
api_router.include_router(analyses.router)
api_router.include_router(drafts.router)
api_router.include_router(exports.router)
api_router.include_router(legal_sources.router)
