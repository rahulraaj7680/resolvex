"""Assignment management endpoints for administrators and maintenance staff."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models.domain import Assignment, AssignmentStatus, Issue, IssueStatus, User, UserRole
from app.schemas.schemas import AssignmentCreate, AssignmentRead, AssignmentUpdate
from app.services.issue_service import (
    create_notifications,
    dispatch_ws_notifications,
    record_history,
)

router = APIRouter(prefix="/assignments", tags=["Assignments"])


def _serialize_assignment(asg: Assignment) -> AssignmentRead:
    return AssignmentRead(
        id=asg.id,
        issue_id=asg.issue_id,
        issue_title=asg.issue.title if asg.issue else None,
        issue_status=asg.issue.status if asg.issue else None,
        issue_priority=asg.issue.priority if asg.issue else None,
        staff_id=asg.staff_id,
        staff_name=asg.staff.full_name if asg.staff else None,
        assigned_by_id=asg.assigned_by_id,
        status=asg.status,
        deadline=asg.deadline,
        notes=asg.notes,
        created_at=asg.created_at,
        updated_at=asg.updated_at,
    )


@router.post("", response_model=AssignmentRead, status_code=status.HTTP_201_CREATED)
async def assign_issue(
    payload: AssignmentCreate,
    admin: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    issue = db.get(Issue, payload.issue_id)
    if not issue or issue.is_archived:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Issue not found.")

    staff = db.get(User, payload.staff_id)
    if not staff or staff.role != UserRole.STAFF or not staff.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Target user is not active maintenance staff.")

    # Mark prior active assignments as reassigned
    db.execute(
        update(Assignment)
        .where(Assignment.issue_id == issue.id, Assignment.status == AssignmentStatus.ACTIVE)
        .values(status=AssignmentStatus.REASSIGNED)
    )

    assignment = Assignment(
        issue_id=issue.id,
        staff_id=staff.id,
        assigned_by_id=admin.id,
        status=AssignmentStatus.ACTIVE,
        deadline=payload.deadline or issue.due_at,
        notes=payload.notes,
    )
    db.add(assignment)

    old_assignee = issue.assignee.full_name if issue.assignee else None
    issue.assigned_to_id = staff.id
    if payload.deadline:
        issue.due_at = payload.deadline
    if issue.status in (IssueStatus.SUBMITTED, IssueStatus.UNDER_REVIEW, IssueStatus.REOPENED):
        issue.status = IssueStatus.ASSIGNED

    record_history(
        db,
        issue.id,
        admin.id,
        "staff_assigned",
        old_value=old_assignee,
        new_value=staff.full_name,
        details=payload.notes or f"Assigned to {staff.full_name}",
    )

    notifs = [
        *create_notifications(
            db, [staff.id],
            title="New Maintenance Assignment",
            message=f"You have been assigned: '{issue.title}'.",
            kind="assignment",
            issue_id=issue.id,
        ),
        *create_notifications(
            db, [issue.reporter_id],
            title="Maintenance Staff Assigned",
            message=f"{staff.full_name} has been assigned to your issue '{issue.title}'.",
            kind="status_update",
            issue_id=issue.id,
        ),
    ]
    db.commit()
    await dispatch_ws_notifications(notifs)

    loaded = db.scalar(
        select(Assignment)
        .options(joinedload(Assignment.issue), joinedload(Assignment.staff))
        .where(Assignment.id == assignment.id)
    )
    return _serialize_assignment(loaded)


@router.get("", response_model=list[AssignmentRead])
def list_assignments(
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.STAFF)),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Assignment)
        .options(joinedload(Assignment.issue), joinedload(Assignment.staff))
        .order_by(Assignment.created_at.desc())
    )
    if current_user.role == UserRole.STAFF:
        stmt = stmt.where(Assignment.staff_id == current_user.id)
    return [_serialize_assignment(a) for a in db.scalars(stmt)]


@router.patch("/{assignment_id}", response_model=AssignmentRead)
async def update_assignment(
    assignment_id: str,
    payload: AssignmentUpdate,
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.STAFF)),
    db: Session = Depends(get_db),
):
    asg = db.scalar(
        select(Assignment)
        .options(joinedload(Assignment.issue), joinedload(Assignment.staff))
        .where(Assignment.id == assignment_id)
    )
    if not asg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found.")

    if current_user.role == UserRole.STAFF and asg.staff_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot modify another staff member's assignment.")

    if payload.staff_id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only administrators can reassign staff.")

    if payload.staff_id and payload.staff_id != asg.staff_id:
        new_staff = db.get(User, payload.staff_id)
        if not new_staff or new_staff.role != UserRole.STAFF:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid target staff member.")
        old_name = asg.staff.full_name if asg.staff else None
        asg.staff_id = new_staff.id
        asg.issue.assigned_to_id = new_staff.id
        record_history(
            db, asg.issue_id, current_user.id, "staff_reassigned",
            old_value=old_name, new_value=new_staff.full_name, details=payload.notes,
        )

    if payload.status:
        asg.status = payload.status
    if payload.deadline is not None and current_user.role == UserRole.ADMIN:
        asg.deadline = payload.deadline
        asg.issue.due_at = payload.deadline
    if payload.notes is not None:
        asg.notes = payload.notes

    db.commit()
    db.refresh(asg)
    loaded = db.scalar(
        select(Assignment)
        .options(joinedload(Assignment.issue), joinedload(Assignment.staff))
        .where(Assignment.id == asg.id)
    )
    return _serialize_assignment(loaded)
