"""Celery application and background tasks with synchronous fallback when Redis is unavailable."""

import logging

from celery import Celery

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models.domain import Issue
from app.services.issue_service import run_ai_analysis_for_issue

logger = logging.getLogger(__name__)
settings = get_settings()

celery_app = Celery(
    "resolvex",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)
celery_app.conf.task_always_eager = False
celery_app.conf.broker_connection_retry_on_startup = False


@celery_app.task(name="resolvex.analyze_issue_async")
def analyze_issue_task(issue_id: str) -> str:
    """Run AI classification, duplicate check, and priority scoring in background."""
    db = SessionLocal()
    try:
        issue = db.get(Issue, issue_id)
        if not issue:
            return "not_found"
        run_ai_analysis_for_issue(db, issue)
        db.commit()
        return "analyzed"
    finally:
        db.close()


def enqueue_issue_analysis(issue_id: str) -> None:
    """Queue Celery task when Redis broker is reachable; otherwise silently skip (API runs inline)."""
    try:
        analyze_issue_task.apply_async(args=[issue_id], retry=False)
    except Exception as exc:
        logger.debug("Celery/Redis unavailable, skipping async duplicate enqueue: %s", exc)
