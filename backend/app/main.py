"""FastAPI application entrypoint with CORS, health check, and lifecycle setup."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.services.seed_service import seed_database, seed_reference_data

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Schema migrations are managed explicitly by Alembic (scripts/prestart.py).
    if settings.APP_ENV != "production":
        db = SessionLocal()
        try:
            if settings.SEED_DEMO_DATA:
                seed_database(db)
            else:
                seed_reference_data(db)
        finally:
            db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Smart Campus Issue Reporting & Resolution Platform",
    debug=settings.DEBUG,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_v1_router)


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "ok", "app": settings.APP_NAME}
