"""Aggregates all v1 API routers."""

from fastapi import APIRouter

from app.api.v1 import ai, analytics, assignments, auth, issues, meta, notifications, ws

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth.router)
api_v1_router.include_router(meta.router)
api_v1_router.include_router(issues.router)
api_v1_router.include_router(assignments.router)
api_v1_router.include_router(ai.router)
api_v1_router.include_router(analytics.router)
api_v1_router.include_router(notifications.router)
api_v1_router.include_router(ws.router)
