from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.monitoring import Alert, AlertRule, Application, MetricSnapshot, Project
from app.models.user import User, UserRole
from app.schemas.monitoring import (
    AlertResponse,
    AlertRuleCreateRequest,
    AlertRuleResponse,
    DockerMonitoringResponse,
    MetricSnapshotResponse,
    MonitoringOverviewResponse,
    PrometheusOverviewResponse,
)
from app.services.alert_engine import ensure_default_alert_rules, evaluate_metric_against_rules
from app.services.docker_monitor import DockerMonitorService
from app.services.prometheus_client import PrometheusService

router = APIRouter(prefix="/monitoring", tags=["Monitoring"])


def get_docker_service() -> DockerMonitorService:
    return DockerMonitorService()


def get_prometheus_service() -> PrometheusService:
    return PrometheusService()


@router.get("/overview", response_model=MonitoringOverviewResponse)
def get_monitoring_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    docker_svc: DockerMonitorService = Depends(get_docker_service),
    prom_svc: PrometheusService = Depends(get_prometheus_service),
):
    """Aggregate real project/application counts, Docker status, Prometheus metrics, and active alerts."""
    proj_query = db.query(Project).filter(Project.is_archived.is_(False))
    app_query = db.query(Application).join(Project, Application.project_id == Project.id)
    if current_user.role != UserRole.ADMINISTRATOR:
        proj_query = proj_query.filter(Project.owner_id == current_user.id)
        app_query = app_query.filter(Project.owner_id == current_user.id)

    projects = proj_query.all()
    apps = app_query.all()

    healthy = sum(1 for a in apps if a.status == "healthy")
    unhealthy = sum(1 for a in apps if a.status == "unhealthy")
    unknown = sum(1 for a in apps if a.status not in ("healthy", "unhealthy"))
    active_alerts = db.query(Alert).filter(Alert.status == "firing").count()

    docker_res = docker_svc.collect_containers()
    prom_res = prom_svc.get_overview()

    if prom_res.available:
        if prom_res.cpu_usage_percent is not None:
            db.add(
                MetricSnapshot(
                    source="prometheus",
                    target_name="cluster",
                    metric_name="cpu_percent",
                    metric_value=prom_res.cpu_usage_percent,
                    unit="%",
                )
            )
            evaluate_metric_against_rules(
                db=db,
                metric_type="cpu_percent",
                value=prom_res.cpu_usage_percent,
                source="prometheus",
                target_name="cluster",
            )
        if prom_res.memory_usage_percent is not None:
            db.add(
                MetricSnapshot(
                    source="prometheus",
                    target_name="cluster",
                    metric_name="memory_percent",
                    metric_value=prom_res.memory_usage_percent,
                    unit="%",
                )
            )
            evaluate_metric_against_rules(
                db=db,
                metric_type="memory_percent",
                value=prom_res.memory_usage_percent,
                source="prometheus",
                target_name="cluster",
            )
        db.commit()

    return MonitoringOverviewResponse(
        total_projects=len(projects),
        total_applications=len(apps),
        healthy_applications=healthy,
        unhealthy_applications=unhealthy,
        unknown_applications=unknown,
        active_alerts=active_alerts,
        docker_available=docker_res.available,
        docker_error=docker_res.error,
        container_count=len(docker_res.containers) if docker_res.available else None,
        prometheus_available=prom_res.available,
        prometheus_error=prom_res.error,
        cpu_usage_percent=prom_res.cpu_usage_percent,
        memory_usage_percent=prom_res.memory_usage_percent,
        collected_at=datetime.now(timezone.utc),
    )


@router.get("/containers", response_model=DockerMonitoringResponse)
def get_docker_containers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    docker_svc: DockerMonitorService = Depends(get_docker_service),
):
    """Collect read-only Docker container metrics and evaluate restart thresholds."""
    res = docker_svc.collect_containers()
    if res.available:
        for c in res.containers:
            if c.restart_count > 0:
                evaluate_metric_against_rules(
                    db=db,
                    metric_type="container_restarts",
                    value=float(c.restart_count),
                    source="docker",
                    target_name=c.name,
                )
    return res


@router.get("/prometheus", response_model=PrometheusOverviewResponse)
def get_prometheus_metrics(
    current_user: User = Depends(get_current_user),
    prom_svc: PrometheusService = Depends(get_prometheus_service),
):
    return prom_svc.get_overview()


@router.get("/metrics", response_model=List[MetricSnapshotResponse])
def get_metric_snapshots(
    application_id: Optional[str] = None,
    metric_name: Optional[str] = None,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return historical recorded metric snapshots."""
    query = db.query(MetricSnapshot)
    if application_id:
        query = query.filter(MetricSnapshot.application_id == application_id)
    if metric_name:
        query = query.filter(MetricSnapshot.metric_name == metric_name)
    return query.order_by(MetricSnapshot.recorded_at.desc()).limit(min(limit, 200)).all()


@router.get("/rules", response_model=List[AlertRuleResponse])
def list_alert_rules(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_default_alert_rules(db)
    return db.query(AlertRule).order_by(AlertRule.created_at.desc()).all()


@router.post("/rules", response_model=AlertRuleResponse, status_code=status.HTTP_201_CREATED)
def create_alert_rule(
    payload: AlertRuleCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == UserRole.VIEWER:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Viewers cannot create alert rules",
        )
    rule = AlertRule(**payload.model_dump())
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.get("/alerts", response_model=List[AlertResponse])
def list_alerts(
    status_filter: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Alert)
    if status_filter:
        query = query.filter(Alert.status == status_filter)
    return query.order_by(Alert.triggered_at.desc()).limit(100).all()
