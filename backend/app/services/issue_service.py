"""Domain logic for issue lifecycle transitions, audit logging, AI enrichment, and notifications."""

from datetime import datetime, timezone
from typing import Iterable

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.ws_manager import ws_manager
from app.models.domain import (
    AIAnalysis,
    Category,
    Issue,
    IssueHistory,
    IssueStatus,
    Notification,
    User,
    UserRole,
)
from app.services.ai_service import ai_engine

ALLOWED_TRANSITIONS: dict[IssueStatus, set[IssueStatus]] = {
    IssueStatus.SUBMITTED: {IssueStatus.UNDER_REVIEW, IssueStatus.ASSIGNED, IssueStatus.REJECTED},
    IssueStatus.UNDER_REVIEW: {IssueStatus.ASSIGNED, IssueStatus.IN_PROGRESS, IssueStatus.REJECTED},
    IssueStatus.ASSIGNED: {IssueStatus.IN_PROGRESS, IssueStatus.UNDER_REVIEW, IssueStatus.REJECTED},
    IssueStatus.IN_PROGRESS: {IssueStatus.RESOLVED, IssueStatus.ASSIGNED},
    IssueStatus.RESOLVED: {IssueStatus.CLOSED, IssueStatus.REOPENED},
    IssueStatus.CLOSED: {IssueStatus.REOPENED},
    IssueStatus.REJECTED: {IssueStatus.REOPENED},
    IssueStatus.REOPENED: {IssueStatus.UNDER_REVIEW, IssueStatus.ASSIGNED, IssueStatus.IN_PROGRESS},
}


def validate_status_transition(current: IssueStatus, target: IssueStatus) -> None:
    if current == target:
        return
    allowed = ALLOWED_TRANSITIONS.get(current, set())
    if target not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status transition from '{current.value}' to '{target.value}'.",
        )


def record_history(
    db: Session,
    issue_id: str,
    actor_id: str | None,
    action: str,
    old_value: str | None = None,
    new_value: str | None = None,
    details: str | None = None,
) -> IssueHistory:
    entry = IssueHistory(
        issue_id=issue_id,
        actor_id=actor_id,
        action=action,
        old_value=old_value,
        new_value=new_value,
        details=details,
    )
    db.add(entry)
    return entry


def create_notifications(
    db: Session,
    user_ids: Iterable[str],
    title: str,
    message: str,
    kind: str = "info",
    issue_id: str | None = None,
) -> list[Notification]:
    created: list[Notification] = []
    for uid in set(user_ids):
        notif = Notification(
            user_id=uid,
            issue_id=issue_id,
            title=title,
            message=message,
            kind=kind,
        )
        db.add(notif)
        created.append(notif)
    return created


async def dispatch_ws_notifications(notifications: list[Notification]) -> None:
    for notif in notifications:
        await ws_manager.send_to_user(
            notif.user_id,
            {
                "type": "notification",
                "data": {
                    "id": notif.id,
                    "issue_id": notif.issue_id,
                    "title": notif.title,
                    "message": notif.message,
                    "kind": notif.kind,
                    "is_read": notif.is_read,
                    "created_at": notif.created_at.isoformat() if notif.created_at else datetime.now(timezone.utc).isoformat(),
                },
            },
        )


def run_ai_analysis_for_issue(db: Session, issue: Issue) -> AIAnalysis:
    """Compute AI classification, duplicates, and priority recommendation for an issue."""
    open_issues = list(
        db.scalars(
            select(Issue).where(
                Issue.id != issue.id,
                Issue.is_archived.is_(False),
                Issue.status.notin_([IssueStatus.CLOSED, IssueStatus.REJECTED]),
            )
        )
    )
    classification = ai_engine.classify_issue(issue.title, issue.description)
    duplicates = ai_engine.find_duplicates(
        issue.title,
        issue.description,
        open_issues,
        location_id=issue.location_id,
        exclude_issue_id=issue.id,
    )
    priority_rec = ai_engine.recommend_priority(
        issue.title,
        issue.description,
        category_slug=classification["suggested_category_slug"],
        affected_users_count=issue.affected_users_count,
    )

    serialized_dups = [
        {
            "issue_id": d["issue_id"],
            "title": d["title"],
            "status": d["status"],
            "similarity": d["similarity"],
            "location_label": d["location_label"],
        }
        for d in duplicates
    ]

    analysis = AIAnalysis(
        issue_id=issue.id,
        suggested_category_slug=classification["suggested_category_slug"],
        suggested_category_name=classification["suggested_category_name"],
        category_confidence=classification["confidence"],
        suggested_priority=priority_rec["suggested_priority"].value,
        priority_score=priority_rec["score"],
        priority_reasons=priority_rec["reasons"],
        potential_duplicates=serialized_dups,
    )
    db.add(analysis)
    return analysis


def resolve_category_by_slug(db: Session, slug: str) -> Category | None:
    return db.scalar(select(Category).where(Category.slug == slug))


def get_admin_user_ids(db: Session) -> list[str]:
    return list(db.scalars(select(User.id).where(User.role == UserRole.ADMIN, User.is_active.is_(True))))
