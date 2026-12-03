# ResolveX Architecture & Database Design

## System Overview

- **Frontend:** React 18 + TypeScript + Vite + Tailwind CSS + TanStack Query + Recharts
- **Backend:** FastAPI + SQLAlchemy 2.0 + Alembic + PyJWT + Argon2 (`pwdlib`) + WebSockets
- **AI Engine:** Scikit-learn TF-IDF + Multinomial Naive Bayes classifier, cosine-similarity duplicate detector, and explainable multi-factor priority scoring engine (`app/services/ai_service.py`)
- **Background Tasks:** Celery worker (`app/tasks/celery_app.py`) backed by Redis, with inline API execution fallback for local development
- **Database:** PostgreSQL in Docker/production (`psycopg`), SQLite zero-config default for local development

## Database Tables (11 Core Entities)

1. `departments` — Academic & administrative units
2. `users` — Accounts with `student`, `faculty`, `staff`, `admin` roles
3. `locations` — Campus buildings, floors, rooms, and zones
4. `categories` — Issue categories with default SLA hours
5. `issues` — Primary complaint records with lifecycle status and priority
6. `assignments` — Staff dispatch history and deadlines
7. `comments` — Public discussions and staff/admin internal notes
8. `attachments` — Supporting photos and staff resolution evidence
9. `notifications` — Per-user alerts synced over WebSockets
10. `issue_history` — Immutable audit log of creations, assignments, overrides, and status changes
11. `ai_analysis` — Stored category predictions, priority scores, and duplicate candidates
