import time
from datetime import datetime, timezone

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.monitoring import Application, MetricSnapshot
from app.services.alert_engine import evaluate_metric_against_rules


async def check_application_health(db: Session, app: Application) -> Application:
    """Execute an HTTP health check against an Application and record metrics + alerts."""
    if not app.health_check_url:
        return app

    settings = get_settings()
    now = datetime.now(timezone.utc)
    start = time.perf_counter()
    http_status: int | None = None
    response_time_ms: float | None = None
    new_status = "unhealthy"
    unavailable_flag = 1.0

    try:
        async with httpx.AsyncClient(timeout=settings.HEALTH_CHECK_TIMEOUT_SECONDS) as client:
            res = await client.get(app.health_check_url, follow_redirects=True)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
            http_status = res.status_code
            response_time_ms = elapsed_ms
            if 200 <= res.status_code < 400:
                new_status = "healthy"
                unavailable_flag = 0.0
            else:
                new_status = "unhealthy"
                unavailable_flag = 1.0
    except Exception:
        response_time_ms = round((time.perf_counter() - start) * 1000.0, 2)
        new_status = "unhealthy"
        unavailable_flag = 1.0

    app.status = new_status
    app.last_checked_at = now
    app.last_response_time_ms = response_time_ms
    app.last_http_status = http_status

    db.add(
        MetricSnapshot(
            application_id=app.id,
            source="health_check",
            target_name=app.name,
            metric_name="http_response_time_ms",
            metric_value=response_time_ms or 0.0,
            unit="ms",
            recorded_at=now,
        )
    )
    db.add(
        MetricSnapshot(
            application_id=app.id,
            source="health_check",
            target_name=app.name,
            metric_name="availability",
            metric_value=0.0 if unavailable_flag == 1.0 else 1.0,
            unit="up",
            recorded_at=now,
        )
    )
    db.commit()
    db.refresh(app)

    evaluate_metric_against_rules(
        db=db,
        metric_type="app_unavailable",
        value=unavailable_flag,
        source="health_check",
        target_name=app.name,
        project_id=app.project_id,
        application_id=app.id,
    )
    return app
