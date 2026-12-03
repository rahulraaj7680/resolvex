"""Pydantic v2 schemas for requests and responses across ResolveX APIs."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.domain import AssignmentStatus, IssuePriority, IssueStatus, UserRole


# ── Auth & Users ────────────────────────────────────────────────────────────────

class UserRegister(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=6, max_length=128)
    role: UserRole = UserRole.STUDENT
    department_id: str | None = None
    specialty: str | None = None


class UserLogin(BaseModel):
    email: str
    password: str


class UserSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    full_name: str
    role: UserRole
    department_id: str | None = None
    specialty: str | None = None
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSummary


# ── Reference Metadata ──────────────────────────────────────────────────────────

class DepartmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    code: str
    description: str | None = None


class LocationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    building: str
    floor: str
    room: str
    zone: str | None = None


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    slug: str
    description: str | None = None
    default_sla_hours: int


# ── AI Schemas ──────────────────────────────────────────────────────────────────

class AIClassifyRequest(BaseModel):
    title: str = ""
    description: str = Field(min_length=3)


class AIClassifyCandidate(BaseModel):
    slug: str
    name: str
    confidence: float


class AIClassifyResponse(BaseModel):
    suggested_category_slug: str
    suggested_category_name: str
    confidence: float
    explanation: str
    candidates: list[AIClassifyCandidate]


class AIDuplicateRequest(BaseModel):
    title: str = ""
    description: str = Field(min_length=3)
    location_id: str | None = None
    exclude_issue_id: str | None = None


class AIDuplicateMatch(BaseModel):
    issue_id: str
    title: str
    status: str
    priority: str
    similarity: float
    location_label: str | None = None
    created_at: datetime


class AIDuplicateResponse(BaseModel):
    matches: list[AIDuplicateMatch]


class AIPriorityRequest(BaseModel):
    title: str = ""
    description: str = Field(min_length=3)
    category_slug: str | None = None
    affected_users_count: int = Field(default=1, ge=1, le=5000)
    pending_hours: float = Field(default=0.0, ge=0.0)


class AIPriorityResponse(BaseModel):
    suggested_priority: IssuePriority
    score: float
    reasons: list[str]


class AIAnalysisRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    suggested_category_slug: str
    suggested_category_name: str
    category_confidence: float
    suggested_priority: str
    priority_score: float
    priority_reasons: list[str]
    potential_duplicates: list[dict[str, Any]]
    created_at: datetime


# ── Issues, Comments, Attachments, History, Assignments ─────────────────────────

class CommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=2000)
    is_internal: bool = False


class CommentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    issue_id: str
    author_id: str
    author_name: str | None = None
    author_role: UserRole | None = None
    content: str
    is_internal: bool
    created_at: datetime


class AttachmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    issue_id: str
    uploaded_by_id: str
    filename: str
    content_type: str
    size_bytes: int
    is_resolution_evidence: bool
    url: str
    created_at: datetime


class IssueHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    action: str
    old_value: str | None = None
    new_value: str | None = None
    details: str | None = None
    actor_name: str | None = None
    created_at: datetime


class AssignmentCreate(BaseModel):
    issue_id: str
    staff_id: str
    deadline: datetime | None = None
    notes: str | None = Field(default=None, max_length=1000)


class AssignmentUpdate(BaseModel):
    status: AssignmentStatus | None = None
    staff_id: str | None = None
    deadline: datetime | None = None
    notes: str | None = Field(default=None, max_length=1000)


class AssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    issue_id: str
    issue_title: str | None = None
    issue_status: IssueStatus | None = None
    issue_priority: IssuePriority | None = None
    staff_id: str
    staff_name: str | None = None
    assigned_by_id: str
    status: AssignmentStatus
    deadline: datetime | None = None
    notes: str | None = None
    created_at: datetime
    updated_at: datetime


class IssueCreate(BaseModel):
    title: str = Field(min_length=4, max_length=200)
    description: str = Field(min_length=10, max_length=4000)
    category_id: str | None = None
    location_id: str | None = None
    priority: IssuePriority | None = None
    affected_users_count: int = Field(default=1, ge=1, le=5000)


class IssueUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=4, max_length=200)
    description: str | None = Field(default=None, min_length=10, max_length=4000)
    status: IssueStatus | None = None
    priority: IssuePriority | None = None
    category_id: str | None = None
    location_id: str | None = None
    due_at: datetime | None = None
    feedback_rating: int | None = Field(default=None, ge=1, le=5)
    feedback_comment: str | None = Field(default=None, max_length=1000)
    note: str | None = Field(default=None, max_length=1000)


class IssueRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    description: str
    status: IssueStatus
    priority: IssuePriority
    affected_users_count: int
    reporter_id: str
    reporter_name: str | None = None
    category_id: str | None = None
    category_name: str | None = None
    location_id: str | None = None
    location_label: str | None = None
    assigned_to_id: str | None = None
    assignee_name: str | None = None
    due_at: datetime | None = None
    resolved_at: datetime | None = None
    feedback_rating: int | None = None
    feedback_comment: str | None = None
    is_archived: bool
    created_at: datetime
    updated_at: datetime
    latest_ai: AIAnalysisRead | None = None


class IssueDetailRead(IssueRead):
    comments: list[CommentRead] = []
    attachments: list[AttachmentRead] = []
    history: list[IssueHistoryRead] = []
    assignments: list[AssignmentRead] = []


# ── Notifications ───────────────────────────────────────────────────────────────

class NotificationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    issue_id: str | None = None
    title: str
    message: str
    kind: str
    is_read: bool
    created_at: datetime


# ── Analytics ───────────────────────────────────────────────────────────────────

class AnalyticsOverview(BaseModel):
    total_issues: int
    pending_issues: int
    in_progress_issues: int
    resolved_issues: int
    overdue_issues: int
    avg_resolution_hours: float
    status_breakdown: dict[str, int]
    priority_breakdown: dict[str, int]


class CategoryMetric(BaseModel):
    category: str
    count: int
    resolved: int
    avg_resolution_hours: float


class DepartmentMetric(BaseModel):
    department: str
    count: int


class StaffPerformanceMetric(BaseModel):
    staff_id: str
    staff_name: str
    specialty: str | None = None
    assigned_count: int
    resolved_count: int
    avg_resolution_hours: float


class RecurringIssueCluster(BaseModel):
    category: str
    building: str
    count: int
    latest_title: str


class ResolutionAnalyticsResponse(BaseModel):
    avg_resolution_hours: float
    sla_compliance_rate: float
    by_department: list[DepartmentMetric]
    staff_performance: list[StaffPerformanceMetric]
    recurring_clusters: list[RecurringIssueCluster]
