# ResolveX — Smart Campus Issue Reporting & Resolution Platform

**An AI-powered platform for intelligent campus issue reporting, tracking, and resolution.**

---

## Quick Start (Local Development)

### 1. Backend (FastAPI + SQLite/PostgreSQL)

```bash
cd backend
cp .env.example .env
../.venv/bin/uvicorn app.main:app --reload
```

- API & Swagger UI: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

### 2. Frontend (React + TypeScript + Vite)

```bash
cd frontend
npm run dev
```

- Web App: `http://localhost:5173`

### 3. Demo Accounts (Password: `ResolveX@2026`)

| Role | Email | Capabilities |
|---|---|---|
| Administrator | `admin@resolvex.edu` | Assign staff, override AI priority/category, analytics dashboard |
| Student | `student@resolvex.edu` | Report issues, upload photos, track status, submit feedback |
| Faculty | `faculty@resolvex.edu` | Report academic/lab issues, track resolution |
| Maintenance Staff | `electrician@resolvex.edu` | View assigned tasks, update status, upload resolution evidence |

### 4. Docker Compose (PostgreSQL + Redis + Celery + Nginx)

```bash
docker compose up --build
```

### 5. Running Tests

```bash
cd backend
../.venv/bin/pytest -v
```
