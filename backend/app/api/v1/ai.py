"""AI endpoints: category classification, duplicate detection, and priority recommendation."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.domain import Issue, IssueStatus, User
from app.schemas.schemas import (
    AIClassifyRequest,
    AIClassifyResponse,
    AIDuplicateRequest,
    AIDuplicateResponse,
    AIPriorityRequest,
    AIPriorityResponse,
)
from app.services.ai_service import ai_engine

router = APIRouter(prefix="/ai", tags=["AI Services"])


@router.post("/classify", response_model=AIClassifyResponse)
def classify_issue_text(
    payload: AIClassifyRequest,
    _current_user: User = Depends(get_current_user),
):
    return ai_engine.classify_issue(payload.title, payload.description)


@router.post("/duplicates", response_model=AIDuplicateResponse)
def detect_duplicate_issues(
    payload: AIDuplicateRequest,
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    open_issues = list(
        db.scalars(
            select(Issue)
            .options(joinedload(Issue.location))
            .where(
                Issue.is_archived.is_(False),
                Issue.status.notin_([IssueStatus.CLOSED, IssueStatus.REJECTED]),
            )
        )
    )
    matches = ai_engine.find_duplicates(
        payload.title,
        payload.description,
        open_issues,
        location_id=payload.location_id,
        exclude_issue_id=payload.exclude_issue_id,
    )
    return {"matches": matches}


@router.post("/priority", response_model=AIPriorityResponse)
def recommend_issue_priority(
    payload: AIPriorityRequest,
    _current_user: User = Depends(get_current_user),
):
    return ai_engine.recommend_priority(
        payload.title,
        payload.description,
        category_slug=payload.category_slug,
        affected_users_count=payload.affected_users_count,
        pending_hours=payload.pending_hours,
    )
