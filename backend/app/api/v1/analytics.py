"""Admin analytics endpoints for campus maintenance metrics and recurring issues."""

from collections import Counter, defaultdict
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_roles
from app.core.database import get_db
from app.models.domain import Issue, IssueStatus, User, UserRole
from app.schemas.schemas import (
    AnalyticsOverview,
    CategoryMetric,
    DepartmentMetric,
    RecurringIssueCluster,
    ResolutionAnalyticsResponse,
    StaffPerformanceMetric,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _ensure_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _resolution_hours(issue: Issue) -> float | None:
    if not issue.resolved_at:
        return None
    delta = _ensure_utc(issue.resolved_at) - _ensure_utc(issue.created_at)
    return max(0.0, delta.total_seconds() / 3600.0)


@router.get("/overview", response_model=AnalyticsOverview)
def analytics_overview(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    issues = list(db.scalars(select(Issue).where(Issue.is_archived.is_(False))))
    now = datetime.now(timezone.utc)

    status_counts = Counter(i.status.value for i in issues)
    priority_counts = Counter(i.priority.value for i in issues)
    resolved_list = [
        i for i in issues if i.status in (IssueStatus.RESOLVED, IssueStatus.CLOSED)
    ]
    in_progress = status_counts.get(IssueStatus.IN_PROGRESS.value, 0) + status_counts.get(
        IssueStatus.ASSIGNED.value, 0
    )
    pending = (
        status_counts.get(IssueStatus.SUBMITTED.value, 0)
        + status_counts.get(IssueStatus.UNDER_REVIEW.value, 0)
        + status_counts.get(IssueStatus.REOPENED.value, 0)
    )
    overdue = sum(
        1
        for i in issues
        if i.due_at
        and _ensure_utc(i.due_at) < now
        and i.status not in (IssueStatus.RESOLVED, IssueStatus.CLOSED, IssueStatus.REJECTED)
    )

    hours = [h for i in resolved_list if (h := _resolution_hours(i)) is not None]
    avg_hours = round(sum(hours) / len(hours), 2) if hours else 0.0

    return AnalyticsOverview(
        total_issues=len(issues),
        pending_issues=pending,
        in_progress_issues=in_progress,
        resolved_issues=len(resolved_list),
        overdue_issues=overdue,
        avg_resolution_hours=avg_hours,
        status_breakdown=dict(status_counts),
        priority_breakdown=dict(priority_counts),
    )


@router.get("/categories", response_model=list[CategoryMetric])
def analytics_categories(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    issues = list(
        db.scalars(
            select(Issue)
            .options(joinedload(Issue.category))
            .where(Issue.is_archived.is_(False))
        )
    )
    grouped: dict[str, list[Issue]] = defaultdict(list)
    for issue in issues:
        name = issue.category.name if issue.category else "Uncategorized"
        grouped[name].append(issue)

    metrics: list[CategoryMetric] = []
    for name, items in sorted(grouped.items(), key=lambda kv: len(kv[1]), reverse=True):
        resolved = [i for i in items if i.status in (IssueStatus.RESOLVED, IssueStatus.CLOSED)]
        hours = [h for i in resolved if (h := _resolution_hours(i)) is not None]
        metrics.append(
            CategoryMetric(
                category=name,
                count=len(items),
                resolved=len(resolved),
                avg_resolution_hours=round(sum(hours) / len(hours), 2) if hours else 0.0,
            )
        )
    return metrics


@router.get("/resolution-time", response_model=ResolutionAnalyticsResponse)
def analytics_resolution_time(
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    issues = list(
        db.scalars(
            select(Issue)
            .options(
                joinedload(Issue.reporter).joinedload(User.department),
                joinedload(Issue.category),
                joinedload(Issue.location),
            )
            .where(Issue.is_archived.is_(False))
        )
    )

    resolved = [i for i in issues if i.status in (IssueStatus.RESOLVED, IssueStatus.CLOSED)]
    hours = [h for i in resolved if (h := _resolution_hours(i)) is not None]
    avg_hours = round(sum(hours) / len(hours), 2) if hours else 0.0

    within_sla = sum(
        1
        for i in resolved
        if i.resolved_at and i.due_at and _ensure_utc(i.resolved_at) <= _ensure_utc(i.due_at)
    )
    sla_rate = round((within_sla / len(resolved)) * 100.0, 1) if resolved else 100.0

    # Department breakdown
    dept_counts: Counter[str] = Counter()
    for i in issues:
        dept = (
            i.reporter.department.name
            if i.reporter and i.reporter.department
            else "General Campus"
        )
        dept_counts[dept] += 1
    by_department = [
        DepartmentMetric(department=k, count=v)
        for k, v in dept_counts.most_common()
    ]

    # Staff performance
    staff_users = list(db.scalars(select(User).where(User.role == UserRole.STAFF)))
    staff_perf: list[StaffPerformanceMetric] = []
    for s in staff_users:
        assigned = [i for i in issues if i.assigned_to_id == s.id]
        s_resolved = [i for i in assigned if i.status in (IssueStatus.RESOLVED, IssueStatus.CLOSED)]
        s_hours = [h for i in s_resolved if (h := _resolution_hours(i)) is not None]
        staff_perf.append(
            StaffPerformanceMetric(
                staff_id=s.id,
                staff_name=s.full_name,
                specialty=s.specialty,
                assigned_count=len(assigned),
                resolved_count=len(s_resolved),
                avg_resolution_hours=round(sum(s_hours) / len(s_hours), 2) if s_hours else 0.0,
            )
        )

    # Recurring clusters by (category, building)
    cluster_map: dict[tuple[str, str], list[Issue]] = defaultdict(list)
    for i in issues:
        cat_name = i.category.name if i.category else "Uncategorized"
        bld_name = i.location.building if i.location else "Unspecified Building"
        cluster_map[(cat_name, bld_name)].append(i)

    recurring = [
        RecurringIssueCluster(
            category=cat,
            building=bld,
            count=len(items),
            latest_title=sorted(items, key=lambda x: x.created_at, reverse=True)[0].title,
        )
        for (cat, bld), items in sorted(cluster_map.items(), key=lambda kv: len(kv[1]), reverse=True)
    ][:6]

    return ResolutionAnalyticsResponse(
        avg_resolution_hours=avg_hours,
        sla_compliance_rate=sla_rate,
        by_department=by_department,
        staff_performance=staff_perf,
        recurring_clusters=recurring,
    )
