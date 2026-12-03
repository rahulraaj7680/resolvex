# ResolveX — API Documentation

Interactive OpenAPI / Swagger documentation is served automatically at `/docs` when running FastAPI.

## Authentication
- `POST /api/v1/auth/register` — Register a `student` or `faculty` account
- `POST /api/v1/auth/login` — Authenticate and receive a Bearer JWT
- `GET /api/v1/auth/me` — Fetch current authenticated user

## Metadata
- `GET /api/v1/meta/departments`
- `GET /api/v1/meta/locations`
- `GET /api/v1/meta/categories`
- `GET /api/v1/meta/staff` *(Admin only)*

## Issues
- `POST /api/v1/issues` — Create complaint (auto-runs AI classification, duplicate check, priority scoring)
- `GET /api/v1/issues` — List role-scoped issues with `status`, `priority`, `category_id`, `search` filters
- `GET /api/v1/issues/{id}` — Full issue details, comments, attachments, assignments, and audit history
- `PATCH /api/v1/issues/{id}` — Role-checked status, priority, category, or feedback updates
- `DELETE /api/v1/issues/{id}` — Archive (Admin) or withdraw while `submitted` (Reporter)
- `POST /api/v1/issues/{id}/comments` — Add public or internal comment
- `POST /api/v1/issues/{id}/attachments` — Upload photo/PDF or staff resolution evidence

## Assignments
- `POST /api/v1/assignments` *(Admin)* — Assign or reassign staff and set SLA deadline
- `GET /api/v1/assignments` *(Admin / Staff)* — List assignments
- `PATCH /api/v1/assignments/{id}` *(Admin / Staff)* — Update assignment status, notes, or assignee

## AI Services
- `POST /api/v1/ai/classify` — Suggest category & confidence score
- `POST /api/v1/ai/duplicates` — Find semantically similar open issues
- `POST /api/v1/ai/priority` — Explainable priority score & reasons

## Notifications & Analytics
- `GET /api/v1/notifications`
- `PATCH /api/v1/notifications/{id}/read`
- `POST /api/v1/notifications/read-all`
- `WS /api/v1/ws/notifications?token=<jwt>`
- `GET /api/v1/analytics/overview` *(Admin)*
- `GET /api/v1/analytics/categories` *(Admin)*
- `GET /api/v1/analytics/resolution-time` *(Admin)*
