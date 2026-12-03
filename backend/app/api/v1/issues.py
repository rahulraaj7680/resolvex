"""Issue management APIs: CRUD, lifecycle updates, comments, attachments, and audit history."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.models.domain import (
    Assignment,
    Attachment,
    Category,
    Comment,
    Issue,
    IssueHistory,
    IssuePriority,
    IssueStatus,
    Location,
    User,
    UserRole,
)
from app.schemas.schemas import (
    AIAnalysisRead,
    AssignmentRead,
    AttachmentRead,
    CommentCreate,
    CommentRead,
    IssueCreate,
    IssueDetailRead,
    IssueHistoryRead,
    IssueRead,
    IssueUpdate,
)
from app.services.issue_service import (
    create_notifications,
    dispatch_ws_notifications,
    get_admin_user_ids,
    record_history,
    resolve_category_by_slug,
    run_ai_analysis_for_issue,
    validate_status_transition,
)
from app.services.storage_service import get_storage_backend

router = APIRouter(prefix="/issues", tags=["Issues"])

ALLOWED_UPLOAD_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".pdf"}


def _serialize_issue(issue: Issue) -> IssueRead:
    latest_ai = issue.ai_analyses[0] if issue.ai_analyses else None
    loc_label = (
        f"{issue.location.building} · {issue.location.floor} · {issue.location.room}"
        if issue.location
        else None
    )
    return IssueRead(
        id=issue.id,
        title=issue.title,
        description=issue.description,
        status=issue.status,
        priority=issue.priority,
        affected_users_count=issue.affected_users_count,
        reporter_id=issue.reporter_id,
        reporter_name=issue.reporter.full_name if issue.reporter else None,
        category_id=issue.category_id,
        category_name=issue.category.name if issue.category else None,
        location_id=issue.location_id,
        location_label=loc_label,
        assigned_to_id=issue.assigned_to_id,
        assignee_name=issue.assignee.full_name if issue.assignee else None,
        due_at=issue.due_at,
        resolved_at=issue.resolved_at,
        feedback_rating=issue.feedback_rating,
        feedback_comment=issue.feedback_comment,
        is_archived=issue.is_archived,
        created_at=issue.created_at,
        updated_at=issue.updated_at,
        latest_ai=AIAnalysisRead.model_validate(latest_ai) if latest_ai else None,
    )


def _serialize_issue_detail(issue: Issue, viewer: User) -> IssueDetailRead:
    base = _serialize_issue(issue)
    visible_comments = [
        CommentRead(
            id=c.id,
            issue_id=c.issue_id,
            author_id=c.author_id,
            author_name=c.author.full_name if c.author else None,
            author_role=c.author.role if c.author else None,
            content=c.content,
            is_internal=c.is_internal,
            created_at=c.created_at,
        )
        for c in issue.comments
        if not c.is_internal or viewer.role in (UserRole.ADMIN, UserRole.STAFF)
    ]
    attachments = [
        AttachmentRead(
            id=a.id,
            issue_id=a.issue_id,
            uploaded_by_id=a.uploaded_by_id,
            filename=a.filename,
            content_type=a.content_type,
            size_bytes=a.size_bytes,
            is_resolution_evidence=a.is_resolution_evidence,
            url=f"/api/v1/issues/{issue.id}/attachments/{a.id}",
            created_at=a.created_at,
        )
        for a in issue.attachments
    ]
    history = [
        IssueHistoryRead(
            id=h.id,
            action=h.action,
            old_value=h.old_value,
            new_value=h.new_value,
            details=h.details,
            actor_name=h.actor.full_name if h.actor else "System",
            created_at=h.created_at,
        )
        for h in issue.history
    ]
    assignments = [
        AssignmentRead(
            id=asg.id,
            issue_id=asg.issue_id,
            issue_title=issue.title,
            issue_status=issue.status,
            issue_priority=issue.priority,
            staff_id=asg.staff_id,
            staff_name=asg.staff.full_name if asg.staff else None,
            assigned_by_id=asg.assigned_by_id,
            status=asg.status,
            deadline=asg.deadline,
            notes=asg.notes,
            created_at=asg.created_at,
            updated_at=asg.updated_at,
        )
        for asg in issue.assignments
    ]
    return IssueDetailRead(
        **base.model_dump(),
        comments=visible_comments,
        attachments=attachments,
        history=history,
        assignments=assignments,
    )


def _load_issue_or_404(db: Session, issue_id: str) -> Issue:
    stmt = (
        select(Issue)
        .options(
            joinedload(Issue.reporter),
            joinedload(Issue.assignee),
            joinedload(Issue.category),
            joinedload(Issue.location),
            selectinload(Issue.ai_analyses),
            selectinload(Issue.comments).joinedload(Comment.author),
            selectinload(Issue.attachments),
            selectinload(Issue.history).joinedload(IssueHistory.actor),
            selectinload(Issue.assignments).joinedload(Assignment.staff),
        )
        .where(Issue.id == issue_id)
    )
    issue = db.scalar(stmt)
    if not issue:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Issue not found.")
    return issue


def _ensure_issue_access(issue: Issue, user: User) -> None:
    if user.role == UserRole.ADMIN:
        return
    if user.role == UserRole.STAFF and issue.assigned_to_id == user.id:
        return
    if user.role in (UserRole.STUDENT, UserRole.FACULTY) and issue.reporter_id == user.id:
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You do not have permission to access this issue.",
    )


@router.post("", response_model=IssueDetailRead, status_code=status.HTTP_201_CREATED)
async def create_issue(
    payload: IssueCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == UserRole.STAFF:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Maintenance staff cannot submit issues through the reporter workflow.",
        )

    if payload.category_id and not db.get(Category, payload.category_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid category_id.")
    if payload.location_id and not db.get(Location, payload.location_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid location_id.")

    issue = Issue(
        title=payload.title.strip(),
        description=payload.description.strip(),
        reporter_id=current_user.id,
        category_id=payload.category_id,
        location_id=payload.location_id,
        priority=payload.priority or IssuePriority.MEDIUM,
        affected_users_count=payload.affected_users_count,
        status=IssueStatus.SUBMITTED,
    )
    db.add(issue)
    db.flush()

    analysis = run_ai_analysis_for_issue(db, issue)

    # Auto-populate category / priority / SLA due date if omitted by reporter
    if not issue.category_id:
        cat = resolve_category_by_slug(db, analysis.suggested_category_slug)
        if cat:
            issue.category_id = cat.id
    if not payload.priority:
        issue.priority = IssuePriority(analysis.suggested_priority)

    sla_hours = 48
    if issue.category_id:
        cat_obj = db.get(Category, issue.category_id)
        if cat_obj:
            sla_hours = cat_obj.default_sla_hours
    issue.due_at = datetime.now(timezone.utc) + timedelta(hours=sla_hours)

    record_history(
        db,
        issue.id,
        current_user.id,
        "issue_created",
        new_value=issue.status.value,
        details=f"AI suggested {analysis.suggested_category_name} ({analysis.suggested_priority})",
    )

    admin_ids = get_admin_user_ids(db)
    notifs = create_notifications(
        db,
        admin_ids,
        title="New Campus Issue Reported",
        message=f"{current_user.full_name} reported: {issue.title}",
        kind="new_issue",
        issue_id=issue.id,
    )
    db.commit()

    await dispatch_ws_notifications(notifs)
    loaded = _load_issue_or_404(db, issue.id)
    return _serialize_issue_detail(loaded, current_user)


@router.get("", response_model=list[IssueRead])
def list_issues(
    status_filter: IssueStatus | None = Query(default=None, alias="status"),
    priority: IssuePriority | None = Query(default=None),
    category_id: str | None = Query(default=None),
    search: str | None = Query(default=None),
    include_archived: bool = False,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Issue)
        .options(
            joinedload(Issue.reporter),
            joinedload(Issue.assignee),
            joinedload(Issue.category),
            joinedload(Issue.location),
            selectinload(Issue.ai_analyses),
        )
        .order_by(Issue.created_at.desc())
    )

    if not include_archived:
        stmt = stmt.where(Issue.is_archived.is_(False))

    if current_user.role in (UserRole.STUDENT, UserRole.FACULTY):
        stmt = stmt.where(Issue.reporter_id == current_user.id)
    elif current_user.role == UserRole.STAFF:
        stmt = stmt.where(Issue.assigned_to_id == current_user.id)

    if status_filter:
        stmt = stmt.where(Issue.status == status_filter)
    if priority:
        stmt = stmt.where(Issue.priority == priority)
    if category_id:
        stmt = stmt.where(Issue.category_id == category_id)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Issue.title.ilike(pattern) | Issue.description.ilike(pattern))

    issues = list(db.scalars(stmt))
    return [_serialize_issue(iss) for iss in issues]


@router.get("/{issue_id}", response_model=IssueDetailRead)
def get_issue(
    issue_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    issue = _load_issue_or_404(db, issue_id)
    _ensure_issue_access(issue, current_user)
    return _serialize_issue_detail(issue, current_user)


@router.patch("/{issue_id}", response_model=IssueDetailRead)
async def update_issue(
    issue_id: str,
    payload: IssueUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    issue = _load_issue_or_404(db, issue_id)
    _ensure_issue_access(issue, current_user)

    notifications_to_send = []

    # Role-specific update permissions
    if current_user.role in (UserRole.STUDENT, UserRole.FACULTY):
        if payload.feedback_rating is not None or payload.feedback_comment is not None:
            if issue.status not in (IssueStatus.RESOLVED, IssueStatus.CLOSED):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Feedback can only be submitted after resolution.",
                )
            issue.feedback_rating = payload.feedback_rating
            issue.feedback_comment = payload.feedback_comment
            record_history(
                db, issue.id, current_user.id, "feedback_submitted",
                new_value=str(payload.feedback_rating),
                details=payload.feedback_comment,
            )

        if payload.status is not None:
            if not (issue.status == IssueStatus.RESOLVED and payload.status == IssueStatus.REOPENED):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Reporters may only reopen a resolved issue.",
                )
            issue.status = IssueStatus.REOPENED
            issue.resolved_at = None
            record_history(
                db, issue.id, current_user.id, "status_changed",
                old_value=IssueStatus.RESOLVED.value,
                new_value=IssueStatus.REOPENED.value,
                details=payload.note or "Reopened by reporter",
            )
            targets = get_admin_user_ids(db) + ([issue.assigned_to_id] if issue.assigned_to_id else [])
            notifications_to_send.extend(
                create_notifications(
                    db, targets,
                    title="Issue Reopened",
                    message=f"'{issue.title}' was reopened by {current_user.full_name}.",
                    kind="warning",
                    issue_id=issue.id,
                )
            )

        if any(v is not None for v in (payload.title, payload.description, payload.category_id, payload.location_id)):
            if issue.status != IssueStatus.SUBMITTED:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Details can only be edited while status is 'submitted'.",
                )
            if payload.title:
                issue.title = payload.title.strip()
            if payload.description:
                issue.description = payload.description.strip()
            if payload.category_id is not None:
                issue.category_id = payload.category_id
            if payload.location_id is not None:
                issue.location_id = payload.location_id
            record_history(db, issue.id, current_user.id, "issue_edited", details="Reporter updated details")

        if payload.priority is not None or payload.due_at is not None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only administrators can modify issue priority or SLA deadlines.",
            )

    elif current_user.role == UserRole.STAFF:
        if any(v is not None for v in (payload.priority, payload.category_id, payload.title, payload.description, payload.due_at)):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Maintenance staff can only update issue status.",
            )
        if payload.status is not None:
            if payload.status not in (IssueStatus.IN_PROGRESS, IssueStatus.RESOLVED):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Staff may only transition assigned issues to 'in_progress' or 'resolved'.",
                )
            validate_status_transition(issue.status, payload.status)
            old_status = issue.status.value
            issue.status = payload.status
            if payload.status == IssueStatus.RESOLVED:
                issue.resolved_at = datetime.now(timezone.utc)
            record_history(
                db, issue.id, current_user.id, "status_changed",
                old_value=old_status,
                new_value=payload.status.value,
                details=payload.note,
            )
            targets = [issue.reporter_id, *get_admin_user_ids(db)]
            notifications_to_send.extend(
                create_notifications(
                    db, targets,
                    title=f"Issue {payload.status.value.replace('_', ' ').title()}",
                    message=f"'{issue.title}' is now {payload.status.value.replace('_', ' ')}.",
                    kind="status_update",
                    issue_id=issue.id,
                )
            )

    else:  # ADMIN
        if payload.title:
            issue.title = payload.title.strip()
        if payload.description:
            issue.description = payload.description.strip()
        if payload.category_id and payload.category_id != issue.category_id:
            if not db.get(Category, payload.category_id):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid category_id.")
            old_cat = issue.category.name if issue.category else None
            issue.category_id = payload.category_id
            new_cat = db.get(Category, payload.category_id)
            record_history(
                db, issue.id, current_user.id, "category_updated",
                old_value=old_cat, new_value=new_cat.name if new_cat else payload.category_id,
            )
        if payload.location_id is not None:
            issue.location_id = payload.location_id
        if payload.due_at is not None:
            issue.due_at = payload.due_at
        if payload.priority and payload.priority != issue.priority:
            old_p = issue.priority.value
            issue.priority = payload.priority
            record_history(
                db, issue.id, current_user.id, "priority_updated",
                old_value=old_p, new_value=payload.priority.value,
                details=payload.note,
            )
        if payload.status and payload.status != issue.status:
            validate_status_transition(issue.status, payload.status)
            old_status = issue.status.value
            issue.status = payload.status
            if payload.status == IssueStatus.RESOLVED and not issue.resolved_at:
                issue.resolved_at = datetime.now(timezone.utc)
            elif payload.status == IssueStatus.REOPENED:
                issue.resolved_at = None
            record_history(
                db, issue.id, current_user.id, "status_changed",
                old_value=old_status, new_value=payload.status.value,
                details=payload.note,
            )
            targets = [issue.reporter_id] + ([issue.assigned_to_id] if issue.assigned_to_id else [])
            notifications_to_send.extend(
                create_notifications(
                    db, targets,
                    title="Issue Status Updated",
                    message=f"'{issue.title}' status changed to {payload.status.value.replace('_', ' ')}.",
                    kind="status_update",
                    issue_id=issue.id,
                )
            )

    db.commit()
    await dispatch_ws_notifications(notifications_to_send)
    loaded = _load_issue_or_404(db, issue.id)
    return _serialize_issue_detail(loaded, current_user)


@router.delete("/{issue_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_or_archive_issue(
    issue_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    issue = db.get(Issue, issue_id)
    if not issue:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Issue not found.")

    if current_user.role == UserRole.ADMIN:
        issue.is_archived = True
        record_history(db, issue.id, current_user.id, "issue_archived", details="Archived by administrator")
        db.commit()
        return

    if current_user.role in (UserRole.STUDENT, UserRole.FACULTY) and issue.reporter_id == current_user.id:
        if issue.status != IssueStatus.SUBMITTED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only unreviewed 'submitted' issues can be withdrawn by the reporter.",
            )
        issue.is_archived = True
        record_history(db, issue.id, current_user.id, "issue_withdrawn", details="Withdrawn by reporter")
        db.commit()
        return

    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not permitted to archive this issue.")


@router.post("/{issue_id}/comments", response_model=CommentRead, status_code=status.HTTP_201_CREATED)
async def add_comment(
    issue_id: str,
    payload: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    issue = _load_issue_or_404(db, issue_id)
    _ensure_issue_access(issue, current_user)

    is_internal = payload.is_internal and current_user.role in (UserRole.ADMIN, UserRole.STAFF)
    comment = Comment(
        issue_id=issue.id,
        author_id=current_user.id,
        content=payload.content.strip(),
        is_internal=is_internal,
    )
    db.add(comment)
    record_history(
        db, issue.id, current_user.id, "comment_added",
        details="Internal note" if is_internal else "Public comment",
    )

    notify_ids = [issue.reporter_id]
    if issue.assigned_to_id:
        notify_ids.append(issue.assigned_to_id)
    notify_ids = [uid for uid in notify_ids if uid != current_user.id]

    notifs = []
    if not is_internal and notify_ids:
        notifs = create_notifications(
            db,
            notify_ids,
            title="New Comment on Issue",
            message=f"{current_user.full_name} commented on '{issue.title}'.",
            kind="comment",
            issue_id=issue.id,
        )

    db.commit()
    db.refresh(comment)
    await dispatch_ws_notifications(notifs)
    return CommentRead(
        id=comment.id,
        issue_id=comment.issue_id,
        author_id=comment.author_id,
        author_name=current_user.full_name,
        author_role=current_user.role,
        content=comment.content,
        is_internal=comment.is_internal,
        created_at=comment.created_at,
    )


@router.post("/{issue_id}/attachments", response_model=AttachmentRead, status_code=status.HTTP_201_CREATED)
async def upload_attachment(
    issue_id: str,
    file: UploadFile = File(...),
    is_resolution_evidence: bool = Form(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    issue = _load_issue_or_404(db, issue_id)
    _ensure_issue_access(issue, current_user)

    settings = get_settings()
    orig_name = Path(file.filename or "upload.bin").name
    ext = Path(orig_name).suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_UPLOAD_EXTENSIONS))}",
        )

    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB limit.",
        )

    storage_key = f"issues/{issue.id}/{uuid.uuid4().hex}{ext}"
    storage = get_storage_backend()
    storage.put_bytes(storage_key, content, file.content_type or "application/octet-stream")

    evidence_flag = is_resolution_evidence and current_user.role in (UserRole.STAFF, UserRole.ADMIN)
    attachment = Attachment(
        issue_id=issue.id,
        uploaded_by_id=current_user.id,
        filename=orig_name,
        stored_path=storage_key,
        content_type=file.content_type or "application/octet-stream",
        size_bytes=len(content),
        is_resolution_evidence=evidence_flag,
    )
    db.add(attachment)
    record_history(
        db, issue.id, current_user.id,
        "evidence_uploaded" if evidence_flag else "attachment_uploaded",
        new_value=orig_name,
    )
    db.commit()
    db.refresh(attachment)

    return AttachmentRead(
        id=attachment.id,
        issue_id=attachment.issue_id,
        uploaded_by_id=attachment.uploaded_by_id,
        filename=attachment.filename,
        content_type=attachment.content_type,
        size_bytes=attachment.size_bytes,
        is_resolution_evidence=attachment.is_resolution_evidence,
        url=f"/api/v1/issues/{issue.id}/attachments/{attachment.id}",
        created_at=attachment.created_at,
    )


@router.get("/{issue_id}/attachments/{attachment_id}")
def download_attachment(
    issue_id: str,
    attachment_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    issue = _load_issue_or_404(db, issue_id)
    _ensure_issue_access(issue, current_user)

    attachment = db.get(Attachment, attachment_id)
    if not attachment or attachment.issue_id != issue.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found.")

    storage = get_storage_backend()
    presigned = storage.get_presigned_url(attachment.stored_path)
    if presigned:
        return RedirectResponse(url=presigned, status_code=status.HTTP_307_TEMPORARY_REDIRECT)

    try:
        data = storage.get_bytes(attachment.stored_path)
    except FileNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found.")

    safe_name = Path(attachment.filename).name.replace('"', "")
    return Response(
        content=data,
        media_type=attachment.content_type,
        headers={
            "Content-Disposition": f'inline; filename="{safe_name}"',
            "X-Content-Type-Options": "nosniff",
        },
    )
