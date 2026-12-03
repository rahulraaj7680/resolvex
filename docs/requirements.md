# ResolveX — Functional & Non-Functional Requirements

## User Roles & RBAC
- **Student / Faculty**: Register, sign in, submit issues with optional photos/documents, receive AI category/priority/duplicate hints, track issue status, comment, reopen resolved issues, and submit satisfaction feedback.
- **Maintenance Staff**: View assigned tasks, transition status (`assigned` -> `in_progress` -> `resolved`), add public or internal notes, and upload resolution evidence.
- **Administrator**: Full visibility across all issues, assign/reassign staff with deadlines, override AI-suggested categories and priorities, manage lifecycle statuses (`under_review`, `closed`, `rejected`, `reopened`), and view campus analytics.

## Non-Functional Requirements
- Argon2 password hashing (`pwdlib`) and stateless JWT authentication (`PyJWT`).
- Strict backend-enforced RBAC on all endpoints.
- Parameterized SQLAlchemy ORM queries and Pydantic v2 schema validation.
- Upload restrictions: `.png`, `.jpg`, `.jpeg`, `.webp`, `.pdf` up to 5 MB.
- Real-time notifications via WebSockets (`/api/v1/ws/notifications`) backed by persistent `notifications` records.
