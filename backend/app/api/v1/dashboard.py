from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import AuditLog, User
from app.schemas.dashboard import DashboardOverviewResponse, DemoServicePreview, MetricPoint

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview", response_model=DashboardOverviewResponse)
def get_dashboard_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return real Phase 1 system metrics alongside explicitly labelled demo preview data."""
    db_status = "healthy"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "unhealthy"

    user_count = db.query(func.count(User.id)).scalar() or 0
    audit_count = db.query(func.count(AuditLog.id)).scalar() or 0

    # Clearly labelled demo preview data for Phase 2+ monitoring widgets.
    demo_series = [
        MetricPoint(timestamp="10:00", cpu_percent=24.5, memory_percent=48.2, requests_per_min=310),
        MetricPoint(timestamp="10:05", cpu_percent=28.1, memory_percent=49.0, requests_per_min=345),
        MetricPoint(timestamp="10:10", cpu_percent=32.4, memory_percent=50.6, requests_per_min=390),
        MetricPoint(timestamp="10:15", cpu_percent=29.8, memory_percent=51.1, requests_per_min=365),
        MetricPoint(timestamp="10:20", cpu_percent=35.2, memory_percent=52.4, requests_per_min=420),
        MetricPoint(timestamp="10:25", cpu_percent=31.0, memory_percent=51.8, requests_per_min=380),
    ]

    demo_services = [
        DemoServicePreview(name="payment-api (Demo)", environment="production", status="healthy", uptime_percent=99.98),
        DemoServicePreview(name="auth-gateway (Demo)", environment="production", status="healthy", uptime_percent=99.99),
        DemoServicePreview(name="worker-queue (Demo)", environment="staging", status="degraded", uptime_percent=98.40),
    ]

    return DashboardOverviewResponse(
        phase="Phase 1 — Foundation (v0.1.0)",
        backend_status="healthy",
        database_status=db_status,
        authenticated_user_count=user_count,
        recent_audit_events=audit_count,
        demo_mode=True,
        demo_notice=(
            "Phase 1 Foundation active: User, Auth, and Database status reflect live backend data. "
            "Infrastructure telemetry charts and service previews are clearly labelled DEMO DATA "
            "until Prometheus/Docker monitoring is connected in Phase 2."
        ),
        demo_metrics_series=demo_series,
        demo_services=demo_services,
        generated_at=datetime.now(timezone.utc),
    )
