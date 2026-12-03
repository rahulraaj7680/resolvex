"""Development-only database seeding helper. Strictly disabled in production."""

from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.domain import (
    Assignment,
    AssignmentStatus,
    Category,
    Comment,
    Department,
    Issue,
    IssuePriority,
    IssueStatus,
    Location,
    Notification,
    User,
    UserRole,
)
from app.services.issue_service import record_history, run_ai_analysis_for_issue


def seed_reference_data(db: Session) -> dict[str, object]:
    """Idempotently populate campus departments, locations, and categories."""
    if db.scalar(select(Category.id).limit(1)):
        return {}

    departments = [
        Department(name="Computer Science & Engineering", code="CSE", description="Academic computing labs and classrooms"),
        Department(name="Electrical & Electronics", code="EEE", description="Power systems and electrical labs"),
        Department(name="Campus Facilities & Estates", code="FAC", description="Central campus maintenance and engineering"),
        Department(name="Student Affairs & Hostels", code="HST", description="Residential halls and student amenities"),
    ]
    db.add_all(departments)
    db.flush()

    locations = [
        Location(building="Academic Block A", floor="3rd Floor", room="Classroom 302", zone="North Campus"),
        Location(building="Academic Block A", floor="1st Floor", room="Physics Lab 104", zone="North Campus"),
        Location(building="Central Library", floor="2nd Floor", room="Reading Hall B", zone="Central Quad"),
        Location(building="Engineering Annex", floor="Ground Floor", room="Seminar Hall", zone="East Wing"),
        Location(building="Hostel Block C", floor="2nd Floor", room="Wing C-204", zone="Residential Zone"),
        Location(building="Student Center", floor="1st Floor", room="Cafeteria & Washrooms", zone="Central Quad"),
    ]
    db.add_all(locations)
    db.flush()

    categories = [
        Category(name="Electrical / Equipment", slug="electrical", description="Fans, lighting, sockets, projectors, lab power", default_sla_hours=24),
        Category(name="Plumbing & Water", slug="plumbing", description="Leaks, pipes, taps, washrooms, water coolers", default_sla_hours=18),
        Category(name="IT & Network", slug="it-network", description="Wi-Fi, LAN ports, smart boards, printers", default_sla_hours=24),
        Category(name="Classroom Infrastructure", slug="classroom", description="Desks, chairs, whiteboards, doors, windows", default_sla_hours=48),
        Category(name="HVAC & Cooling", slug="hvac", description="Air conditioning, thermostats, ventilation", default_sla_hours=36),
        Category(name="Hostel Maintenance", slug="hostel", description="Hostel rooms, geysers, furniture, mess", default_sla_hours=36),
        Category(name="Sanitation & Cleanliness", slug="sanitation", description="Waste management, washroom hygiene, sweeping", default_sla_hours=12),
        Category(name="Safety & Security", slug="safety", description="Fire safety, CCTV, emergency exits, exposed hazards", default_sla_hours=6),
    ]
    db.add_all(categories)
    db.commit()
    return {"departments": departments, "locations": locations, "categories": categories}


def seed_database(db: Session, demo_password: str | None = None) -> None:
    """Populate development/test sample users and issues. Never runs in production."""
    settings = get_settings()
    if settings.APP_ENV == "production":
        raise RuntimeError("Demo seeding is forbidden when APP_ENV=production.")

    seed_reference_data(db)
    if db.scalar(select(User.id).limit(1)):
        return

    raw_password = demo_password or settings.DEMO_USER_PASSWORD
    if not raw_password or len(raw_password) < 8:
        raise ValueError("DEMO_USER_PASSWORD (>= 8 chars) must be set when SEED_DEMO_DATA=true.")

    dept_by_code = {d.code: d for d in db.scalars(select(Department))}
    locations = list(db.scalars(select(Location).order_by(Location.building, Location.room)))
    cat_by_slug = {c.slug: c for c in db.scalars(select(Category))}

    now = datetime.now(timezone.utc)
    demo_pw = hash_password(raw_password)

    admin = User(
        email="admin@resolvex.edu",
        full_name="Dr. Priya Nair",
        hashed_password=demo_pw,
        role=UserRole.ADMIN,
        department_id=dept_by_code["FAC"].id,
        specialty="Campus Operations",
    )
    student = User(
        email="student@resolvex.edu",
        full_name="Aarav Sharma",
        hashed_password=demo_pw,
        role=UserRole.STUDENT,
        department_id=dept_by_code["CSE"].id,
    )
    faculty = User(
        email="faculty@resolvex.edu",
        full_name="Prof. Vikram Mehta",
        hashed_password=demo_pw,
        role=UserRole.FACULTY,
        department_id=dept_by_code["EEE"].id,
    )
    staff_elec = User(
        email="electrician@resolvex.edu",
        full_name="Ramesh Verma",
        hashed_password=demo_pw,
        role=UserRole.STAFF,
        department_id=dept_by_code["FAC"].id,
        specialty="Electrical & HVAC",
    )
    staff_plumb = User(
        email="plumber@resolvex.edu",
        full_name="Suresh Patel",
        hashed_password=demo_pw,
        role=UserRole.STAFF,
        department_id=dept_by_code["FAC"].id,
        specialty="Plumbing & Civil",
    )
    staff_it = User(
        email="itsupport@resolvex.edu",
        full_name="Neha Kulkarni",
        hashed_password=demo_pw,
        role=UserRole.STAFF,
        department_id=dept_by_code["CSE"].id,
        specialty="Network & AV Systems",
    )
    db.add_all([admin, student, faculty, staff_elec, staff_plumb, staff_it])
    db.flush()

    sample_issues = [
        {
            "title": "Ceiling fan making loud rattling noise in Classroom 302",
            "description": "The central ceiling fan in Classroom 302 wobbles and makes unusual metallic noise during lectures.",
            "status": IssueStatus.ASSIGNED,
            "priority": IssuePriority.MEDIUM,
            "affected_users_count": 45,
            "reporter": student,
            "category": cat_by_slug["electrical"],
            "location": locations[0],
            "assignee": staff_elec,
            "created_at": now - timedelta(hours=18),
            "due_at": now + timedelta(hours=6),
        },
        {
            "title": "Water pipe leakage near Central Library reading hall",
            "description": "Continuous water dripping from the ceiling pipe outside Reading Hall B causing a slippery corridor floor.",
            "status": IssueStatus.IN_PROGRESS,
            "priority": IssuePriority.HIGH,
            "affected_users_count": 120,
            "reporter": faculty,
            "category": cat_by_slug["plumbing"],
            "location": locations[2],
            "assignee": staff_plumb,
            "created_at": now - timedelta(hours=10),
            "due_at": now + timedelta(hours=8),
        },
        {
            "title": "Campus Wi-Fi access point offline in Seminar Hall",
            "description": "Wi-Fi signal drops every few minutes and Ethernet wall ports show no link during guest seminar.",
            "status": IssueStatus.UNDER_REVIEW,
            "priority": IssuePriority.HIGH,
            "affected_users_count": 80,
            "reporter": faculty,
            "category": cat_by_slug["it-network"],
            "location": locations[3],
            "assignee": None,
            "created_at": now - timedelta(hours=5),
            "due_at": now + timedelta(hours=19),
        },
        {
            "title": "Geyser hot water heater not heating in Hostel Wing C-204",
            "description": "The shared corridor geyser indicator turns on but water stays cold since yesterday evening.",
            "status": IssueStatus.RESOLVED,
            "priority": IssuePriority.MEDIUM,
            "affected_users_count": 16,
            "reporter": student,
            "category": cat_by_slug["hostel"],
            "location": locations[4],
            "assignee": staff_elec,
            "created_at": now - timedelta(hours=36),
            "resolved_at": now - timedelta(hours=8),
            "due_at": now - timedelta(hours=4),
        },
        {
            "title": "Broken lab power socket sparking in Physics Lab 104",
            "description": "Wall power outlet near bench 4 sparked when plugging in oscilloscope power supply. Immediate safety check needed.",
            "status": IssueStatus.SUBMITTED,
            "priority": IssuePriority.CRITICAL,
            "affected_users_count": 30,
            "reporter": faculty,
            "category": cat_by_slug["safety"],
            "location": locations[1],
            "assignee": None,
            "created_at": now - timedelta(hours=1),
            "due_at": now + timedelta(hours=5),
        },
        {
            "title": "Cafeteria washroom drainage clogged and overflowing",
            "description": "Sink drain in the Student Center washroom is blocked, causing water stagnation and unpleasant odor.",
            "status": IssueStatus.CLOSED,
            "priority": IssuePriority.HIGH,
            "affected_users_count": 90,
            "reporter": student,
            "category": cat_by_slug["plumbing"],
            "location": locations[5],
            "assignee": staff_plumb,
            "created_at": now - timedelta(days=3),
            "resolved_at": now - timedelta(days=2, hours=10),
            "due_at": now - timedelta(days=2),
        },
    ]

    for item in sample_issues:
        issue = Issue(
            title=item["title"],
            description=item["description"],
            status=item["status"],
            priority=item["priority"],
            affected_users_count=item["affected_users_count"],
            reporter_id=item["reporter"].id,
            category_id=item["category"].id,
            location_id=item["location"].id,
            assigned_to_id=item["assignee"].id if item["assignee"] else None,
            due_at=item["due_at"],
            resolved_at=item.get("resolved_at"),
            created_at=item["created_at"],
            updated_at=item["created_at"],
        )
        db.add(issue)
        db.flush()

        record_history(
            db,
            issue.id,
            item["reporter"].id,
            "issue_created",
            new_value=item["status"].value,
            details="Issue submitted to ResolveX",
        )

        if item["assignee"]:
            assignment = Assignment(
                issue_id=issue.id,
                staff_id=item["assignee"].id,
                assigned_by_id=admin.id,
                status=(
                    AssignmentStatus.COMPLETED
                    if item["status"] in (IssueStatus.RESOLVED, IssueStatus.CLOSED)
                    else AssignmentStatus.ACTIVE
                ),
                deadline=item["due_at"],
                notes="Initial dispatch by Campus Operations",
            )
            db.add(assignment)
            record_history(
                db,
                issue.id,
                admin.id,
                "staff_assigned",
                new_value=item["assignee"].full_name,
                details=f"Assigned to {item['assignee'].full_name}",
            )

        if item["status"] in (IssueStatus.IN_PROGRESS, IssueStatus.RESOLVED, IssueStatus.CLOSED):
            db.add(
                Comment(
                    issue_id=issue.id,
                    author_id=item["assignee"].id if item["assignee"] else admin.id,
                    content="Inspection completed on site; replacement parts and maintenance workflow underway.",
                    is_internal=False,
                )
            )

        run_ai_analysis_for_issue(db, issue)

    db.add(
        Notification(
            user_id=student.id,
            title="Welcome to ResolveX",
            message="Track your submitted campus complaints and receive real-time status updates here.",
            kind="info",
        )
    )
    db.commit()
