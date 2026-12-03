# ResolveX — Database Design

All 11 tables use UUID string primary keys (`String(36)`) and UTC `created_at` / `updated_at` timestamps.

| Table | Purpose | Key Relationships |
|---|---|---|
| `departments` | Academic & administrative units | `users.department_id -> departments.id` |
| `users` | Accounts across 4 RBAC roles | `issues.reporter_id`, `issues.assigned_to_id` |
| `locations` | Building, floor, room, zone | `issues.location_id -> locations.id` |
| `categories` | Complaint categories + SLA hours | `issues.category_id -> categories.id` |
| `issues` | Core complaint records & lifecycle state | Links to `users`, `categories`, `locations` |
| `assignments` | Staff dispatch history & deadlines | `assignments.issue_id -> issues.id` |
| `comments` | Public & internal discussion thread | `comments.issue_id -> issues.id` |
| `attachments` | Reporter photos & staff evidence | `attachments.issue_id -> issues.id` |
| `notifications` | User alert inbox | `notifications.user_id -> users.id` |
| `issue_history` | Immutable audit log | `issue_history.issue_id -> issues.id` |
| `ai_analysis` | Stored AI classification, duplicates & score | `ai_analysis.issue_id -> issues.id` |

Migrations are managed with Alembic (`backend/alembic/versions/fa20c8ad23a0_initial_schema.py`).
