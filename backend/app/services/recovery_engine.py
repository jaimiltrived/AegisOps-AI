import asyncio
import json
import re
from datetime import datetime, timezone
from typing import Dict

import docker
from docker.errors import DockerException
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.incident import Incident, IncidentEvent
from app.models.monitoring import Alert, Application
from app.models.recovery import RecoveryExecution, RecoveryRequest
from app.models.user import AuditLog
from app.schemas.recovery import RecoveryActionCatalogItem
from app.services.health_checker import check_application_health
from app.services.k8s_monitor import KubernetesService
from app.services.loki_client import LokiService
from app.services.notifications import notify_project_owner

SAFE_RESOURCE_PATTERN = re.compile(r"^[a-zA-Z0-9_.:/-]+$")

RECOVERY_ACTION_CATALOG: Dict[str, RecoveryActionCatalogItem] = {
    "restart_docker_container": RecoveryActionCatalogItem(
        action_type="restart_docker_container",
        title="Restart Docker Container",
        description="Safely restart an allowlisted local Docker container via Docker Engine API.",
        impact_level="High",
        requires_approval=True,
    ),
    "run_health_check": RecoveryActionCatalogItem(
        action_type="run_health_check",
        title="Run Application Health Check",
        description="Execute an HTTP health probe against a registered application.",
        impact_level="Low",
        requires_approval=False,
    ),
    "collect_diagnostic_logs": RecoveryActionCatalogItem(
        action_type="collect_diagnostic_logs",
        title="Collect Diagnostic Logs",
        description="Collect recent Loki log lines for diagnostics without modifying infrastructure.",
        impact_level="Low",
        requires_approval=False,
    ),
    "rollback_deployment_plan": RecoveryActionCatalogItem(
        action_type="rollback_deployment_plan",
        title="Prepare Deployment Rollback",
        description="Validate target service and prepare a controlled rollback step (requires approval).",
        impact_level="High",
        requires_approval=True,
    ),
    "restart_k8s_pod": RecoveryActionCatalogItem(
        action_type="restart_k8s_pod",
        title="Restart Kubernetes Pod",
        description="Delete an unhealthy Kubernetes pod so its controller recreates it (requires approval).",
        impact_level="High",
        requires_approval=True,
    ),
    "scale_k8s_deployment": RecoveryActionCatalogItem(
        action_type="scale_k8s_deployment",
        title="Scale Kubernetes Deployment",
        description="Scale an authorized Kubernetes deployment within bounded limits 1..10 (requires approval).",
        impact_level="High",
        requires_approval=True,
    ),
}


class EmergencyControlState:
    """In-memory runtime override for the emergency kill switch."""

    def __init__(self):
        self._override: bool | None = None

    def is_disabled(self) -> bool:
        if self._override is not None:
            return self._override
        return get_settings().RECOVERY_EMERGENCY_DISABLE

    def set_disabled(self, disabled: bool) -> None:
        self._override = disabled


emergency_control = EmergencyControlState()


def validate_recovery_target(target_resource: str) -> None:
    if not SAFE_RESOURCE_PATTERN.match(target_resource):
        raise ValueError("Target resource contains disallowed characters")


class RecoveryExecutionEngine:
    """Policy-controlled execution engine. Never executes arbitrary shell commands."""

    def __init__(self, docker_client_factory=None, loki_service=None, k8s_service=None):
        self._docker_client_factory = docker_client_factory
        self._loki_service = loki_service or LokiService()
        self._k8s_service = k8s_service or KubernetesService()

    def _get_docker_client(self):
        if self._docker_client_factory is not None:
            return self._docker_client_factory()
        settings = get_settings()
        timeout = settings.RECOVERY_EXECUTION_TIMEOUT_SECONDS
        if settings.DOCKER_HOST:
            return docker.DockerClient(base_url=settings.DOCKER_HOST, timeout=timeout)
        return docker.from_env(timeout=timeout)

    async def execute_request(
        self, db: Session, req: RecoveryRequest, actor_id: str
    ) -> RecoveryExecution:
        started_at = datetime.now(timezone.utc)
        validate_recovery_target(req.target_resource)

        if req.dry_run:
            completed_at = datetime.now(timezone.utc)
            execution = RecoveryExecution(
                request_id=req.id,
                status="dry_run_passed",
                output=f"[DRY-RUN] Validated policy and parameters for '{req.action_type}' on '{req.target_resource}'. No changes applied.",
                verification_status="not_applicable",
                started_at=started_at,
                completed_at=completed_at,
            )
            req.execution_status = "succeeded"
            req.executed_at = completed_at
            db.add(execution)
            self._record_audit_and_incident(db, req, execution, actor_id)
            db.commit()
            db.refresh(execution)
            return execution

        req.execution_status = "executing"
        db.flush()

        exec_status = "failed"
        output = ""
        verification_status = "not_applicable"

        if req.action_type == "restart_docker_container":
            try:
                client = self._get_docker_client()
                container = client.containers.get(req.target_resource)
                container.restart(timeout=get_settings().RECOVERY_EXECUTION_TIMEOUT_SECONDS)
                exec_status = "succeeded"
                output = f"Container '{req.target_resource}' restarted successfully via Docker Engine API."
            except (DockerException, Exception) as exc:
                exec_status = "failed"
                output = f"Docker container restart failed: {exc}"

        elif req.action_type == "run_health_check":
            if req.application_id:
                app_obj = db.query(Application).filter(Application.id == req.application_id).first()
                if app_obj and app_obj.health_check_url:
                    checked = await check_application_health(db, app_obj)
                    exec_status = "succeeded"
                    output = f"Health check completed: status={checked.status}, http={checked.last_http_status}, latency={checked.last_response_time_ms}ms"
                    verification_status = checked.status
                else:
                    output = "Application not found or missing health_check_url."
            else:
                output = "No application_id linked for health check."

        elif req.action_type == "collect_diagnostic_logs":
            loki_res = self._loki_service.query_logs(
                logql=f'{{app="{req.target_resource}"}}', limit=20, lookback_minutes=30
            )
            if loki_res.available:
                exec_status = "succeeded"
                output = f"Collected {len(loki_res.entries)} diagnostic log lines from Loki for '{req.target_resource}'."
            else:
                exec_status = "failed"
                output = f"Diagnostic log collection failed: {loki_res.error}"

        elif req.action_type == "rollback_deployment_plan":
            exec_status = "succeeded"
            output = (
                f"[ADVISORY PLAN ONLY] Rollback plan prepared for '{req.target_resource}'. "
                "No live deployment provider connected; manual/CI execution required."
            )

        elif req.action_type == "restart_k8s_pod":
            params = json.loads(req.parameters_json or "{}")
            ns = str(params.get("namespace") or get_settings().K8S_NAMESPACE)
            try:
                output = self._k8s_service.restart_pod(pod_name=req.target_resource, namespace=ns)
                exec_status = "succeeded"
            except Exception as exc:
                exec_status = "failed"
                output = f"Kubernetes pod restart failed: {exc}"

        elif req.action_type == "scale_k8s_deployment":
            params = json.loads(req.parameters_json or "{}")
            ns = str(params.get("namespace") or get_settings().K8S_NAMESPACE)
            replicas = int(params.get("replicas", 2))
            try:
                output = self._k8s_service.scale_deployment(
                    deployment_name=req.target_resource, namespace=ns, replicas=replicas
                )
                exec_status = "succeeded"
            except Exception as exc:
                exec_status = "failed"
                output = f"Kubernetes deployment scale failed: {exc}"

        # Post-recovery health verification if linked to an application
        if exec_status == "succeeded" and req.application_id and req.action_type != "run_health_check":
            app_obj = db.query(Application).filter(Application.id == req.application_id).first()
            if app_obj and app_obj.health_check_url:
                checked = await check_application_health(db, app_obj)
                if checked.status != "healthy" and req.action_type in ("restart_docker_container", "restart_k8s_pod"):
                    for _ in range(3):
                        await asyncio.sleep(1.5)
                        checked = await check_application_health(db, app_obj)
                        if checked.status == "healthy":
                            break
                verification_status = checked.status
                output += f" Post-recovery health verification: {checked.status}."

        completed_at = datetime.now(timezone.utc)
        req.execution_status = exec_status
        req.executed_at = completed_at

        execution = RecoveryExecution(
            request_id=req.id,
            status=exec_status,
            output=output,
            verification_status=verification_status,
            started_at=started_at,
            completed_at=completed_at,
        )
        db.add(execution)
        self._record_audit_and_incident(db, req, execution, actor_id)
        db.commit()
        db.refresh(execution)
        return execution

    def _record_audit_and_incident(
        self,
        db: Session,
        req: RecoveryRequest,
        execution: RecoveryExecution,
        actor_id: str,
    ) -> None:
        db.add(
            AuditLog(
                user_id=actor_id,
                action=f"recovery.execute.{req.action_type}",
                resource_type="recovery_request",
                resource_id=req.id,
                details=f"status={execution.status}; target={req.target_resource}; dry_run={req.dry_run}",
            )
        )
        notify_project_owner(
            db=db,
            project_id=req.project_id,
            category="recovery",
            severity="Info" if execution.status in ("succeeded", "dry_run_passed") else "High",
            title=f"Recovery {execution.status}: {req.action_type}",
            message=execution.output[:300],
            resource_type="recovery_request",
            resource_id=req.id,
        )
        if req.incident_id:
            inc = db.query(Incident).filter(Incident.id == req.incident_id).first()
            if inc:
                if execution.status == "succeeded" and execution.verification_status == "healthy":
                    other_firing = (
                        db.query(Alert)
                        .filter(
                            Alert.application_id == req.application_id,
                            Alert.status == "firing",
                        )
                        .count()
                    )
                    if other_firing == 0:
                        inc.status = "Resolved"
                        inc.resolved_at = datetime.now(timezone.utc)
                    else:
                        inc.status = "Investigating"
                elif execution.status == "failed" and inc.status == "Recovering":
                    inc.status = "Failed"
                db.add(
                    IncidentEvent(
                        incident_id=inc.id,
                        actor_id=actor_id,
                        event_type="recovery_executed",
                        message=f"Recovery '{req.action_type}' ({execution.status}): {execution.output}",
                    )
                )
