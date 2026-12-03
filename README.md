# ResolveX — Smart Campus Issue Reporting & Resolution Platform

**An AI-powered platform for intelligent campus issue reporting, tracking, and resolution.**

---

## Quick Start (Local Development)

### 1. Backend (FastAPI + Alembic + SQLite/PostgreSQL)

```bash
cd backend
cp .env.example .env
# Run explicit Alembic migrations and seed campus reference data:
../.venv/bin/python -m scripts.prestart
# Optional (dev only): create an admin or staff account without hardcoded passwords:
../.venv/bin/python -m app.cli create-user --email admin@campus.edu --name "Campus Admin" --role admin
# Start API server:
../.venv/bin/uvicorn app.main:app --reload
```

- API & Swagger UI: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

### 2. Frontend (React + TypeScript + Vite)

```bash
cd frontend
npm install
npm run dev
```

- Web App: `http://localhost:5173`

### 3. Provisioning Production Accounts

Demo seeding is disabled when `APP_ENV=production`, and no default privileged accounts or passwords are shipped. Provision your initial Administrator and Maintenance Staff accounts using the CLI (or sign up Students/Faculty through the UI):

```bash
python -m app.cli create-user --email admin@yourcampus.edu --name "Campus Admin" --role admin
python -m app.cli create-user --email technician@yourcampus.edu --name "Lead Electrician" --role staff --specialty "Electrical"
```

### 4. Production Configuration & Storage

- **Required in production (`APP_ENV=production`):** `DATABASE_URL` (PostgreSQL), `JWT_SECRET_KEY` (>= 32 chars), explicit `CORS_ORIGINS`, `DEBUG=false`, `SEED_DEMO_DATA=false`.
- **Database Migrations:** Run automatically via `python -m scripts.prestart` (`alembic upgrade head`) before Uvicorn starts.
- **Object Storage:** Set `STORAGE_BACKEND=s3` with `S3_BUCKET_NAME`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`, and `S3_ENDPOINT_URL` (compatible with Railway Buckets, AWS S3, and Cloudflare R2). Attachments are served exclusively through RBAC-checked API endpoints.

### 5. Docker Compose (PostgreSQL + Redis + Celery + Nginx)

```bash
docker compose up --build
```

### 6. Running Tests

```bash
cd backend
../.venv/bin/pytest -v
```
