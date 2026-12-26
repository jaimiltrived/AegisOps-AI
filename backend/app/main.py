import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import ai, analytics, applications, auth, automation, dashboard, deployments, health, incidents, kubernetes, monitoring, notifications, projects, recovery, reports, security
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.services.automation_engine import run_due_scheduled_jobs

settings = get_settings()


async def _scheduler_loop() -> None:
    while True:
        try:
            db = SessionLocal()
            try:
                run_due_scheduled_jobs(db)
            finally:
                db.close()
        except Exception:
            pass
        await asyncio.sleep(max(10, settings.AUTOMATION_SCHEDULER_TICK_SECONDS))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    task = None
    if settings.AUTOMATION_SCHEDULER_ENABLED and "PYTEST_CURRENT_TEST" not in os.environ:
        task = asyncio.create_task(_scheduler_loop())
    try:
        yield
    finally:
        if task is not None:
            task.cancel()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered, self-healing DevOps and Site Reliability Engineering platform.",
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix=settings.API_V1_PREFIX)
app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(dashboard.router, prefix=settings.API_V1_PREFIX)
app.include_router(projects.router, prefix=settings.API_V1_PREFIX)
app.include_router(applications.router, prefix=settings.API_V1_PREFIX)
app.include_router(monitoring.router, prefix=settings.API_V1_PREFIX)
app.include_router(incidents.router, prefix=settings.API_V1_PREFIX)
app.include_router(ai.router, prefix=settings.API_V1_PREFIX)
app.include_router(recovery.router, prefix=settings.API_V1_PREFIX)
app.include_router(deployments.router, prefix=settings.API_V1_PREFIX)
app.include_router(security.router, prefix=settings.API_V1_PREFIX)
app.include_router(analytics.router, prefix=settings.API_V1_PREFIX)
app.include_router(reports.router, prefix=settings.API_V1_PREFIX)
app.include_router(notifications.router, prefix=settings.API_V1_PREFIX)
app.include_router(kubernetes.router, prefix=settings.API_V1_PREFIX)
app.include_router(automation.router, prefix=settings.API_V1_PREFIX)


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": f"{settings.API_V1_PREFIX}/health",
    }
