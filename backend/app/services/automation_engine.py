import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.automation import (
    AutomationControl,
    AutomationEvent,
    AutomationExecution,
    AutomationRule,
    ScheduledJob,
)
from app.models.incident import Incident, IncidentEvidence, IncidentEvent
from app.models.monitoring import Application
from app.models.recovery import RecoveryRequest
from app.models.user import AuditLog
from app.services.ai_analyzer import OllamaAnalyzerService
from app.services.health_checker import check_application_health
from app.services.k8s_monitor import KubernetesService
from app.services.notifications import notify_project_owner

logger = logging.getLogger("aegisops.automation")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


DEFAULT_AUTOMATION_RULES = [
    {
        "name": "API Health Recovery",
        "description": "When an application health check fails, collect evidence, run AI RCA, notify owner, and propose controlled recovery.",
        "trigger_event": "app_health_failed",
        "conditions_json": json.dumps({}),
        "actions_json": json.dumps(
            ["collect_evidence", "run_ai_rca", "notify_owner", "propose_recovery"]
        ),
        "risk_level": "medium",
        "approval_policy": "require_approval",
        "cooldown_seconds": 300,
        "timeout_seconds": 60,
        "max_retries": 1,
    },
    {
        "name": "Deployment Failure Triage",
        "description": "Automatically investigate failed deployments and notify the project owner.",
        "trigger_event": "deployment_failed",
        "conditions_json": json.dumps({}),
        "actions_json": json.dumps(["collect_evidence", "run_ai_rca", "notify_owner"]),
        "risk_level": "low",
        "approval_policy": "require_approval",
        "cooldown_seconds": 300,
        "timeout_seconds": 60,
        "max_retries": 1,
    },
    {
        "name": "Kubernetes Pod Failure Triage",
        "description": "Detect failing Kubernetes pods, run AI diagnosis, and notify administrators.",
        "trigger_event": "k8s_pod_failed",
        "conditions_json": json.dumps({}),
        "actions_json": json.dumps(["collect_evidence", "run_ai_rca", "notify_owner"]),
        "risk_level": "medium",
        "approval_policy": "require_approval",
        "cooldown_seconds": 300,
        "timeout_seconds": 60,
        "max_retries": 1,
    },
]

DEFAULT_SCHEDULED_JOBS = [
    {
        "name": "Continuous Application Health Check",
        "job_type": "health_check",
        "interval_seconds": 60,
        "enabled": True,
    },
    {
        "name": "Kubernetes Cluster Pod Check",
        "job_type": "k8s_check",
        "interval_seconds": 120,
        "enabled": True,
    },
    {
        "name": "Stale Incident Detection",
        "job_type": "stale_incident_check",
        "interval_seconds": 300,
        "enabled": True,
    },
    {
        "name": "Daily Operational Summary",
        "job_type": "daily_summary",
        "interval_seconds": 86400,
        "enabled": True,
    },
]


def get_automation_control(db: Session) -> AutomationControl:
    control = db.query(AutomationControl).filter(AutomationControl.id == "global").first()
    if not control:
        control = AutomationControl(id="global", emergency_stop=False, global_paused=False)
        db.add(control)
        db.commit()
        db.refresh(control)
    return control


def ensure_default_automation_setup(db: Session) -> None:
    """Seed baseline automation rules and scheduled jobs on first use."""
    get_automation_control(db)
    if db.query(AutomationRule).count() == 0:
        for rule_def in DEFAULT_AUTOMATION_RULES:
            db.add(AutomationRule(**rule_def))
        db.commit()
    if db.query(ScheduledJob).count() == 0:
        now = _utcnow()
        for job_def in DEFAULT_SCHEDULED_JOBS:
            db.add(
                ScheduledJob(
                    **job_def,
                    next_run_at=now + timedelta(seconds=job_def["interval_seconds"]),
                )
            )
        db.commit()


def _conditions_match(conditions: Dict[str, Any], payload: Dict[str, Any]) -> bool:
    if not conditions:
        return True
    severity_order = {"Low": 1, "Medium": 2, "High": 3, "Critical": 4}
    min_sev = conditions.get("min_severity")
    if min_sev and payload.get("severity"):
        if severity_order.get(str(payload["severity"]), 0) < severity_order.get(str(min_sev), 0):
            return False
    req_env = conditions.get("environment")
    if req_env and payload.get("environment") and payload["environment"] != req_env:
        return False
    return True


def _execute_rule(
    db: Session,
    rule: AutomationRule,
    event: AutomationEvent,
    payload: Dict[str, Any],
    dry_run: bool,
    actor_user_id: Optional[str] = None,
) -> AutomationExecution:
    now = _utcnow()
    steps: List[Dict[str, Any]] = []
    actions: List[str] = json.loads(rule.actions_json or "[]")
    execution = AutomationExecution(
        rule_id=rule.id,
        event_id=event.id,
        project_id=event.project_id or rule.project_id,
        status="running",
        dry_run=dry_run,
        trigger_reason=f"Triggered by {event.event_type} ({event.source})",
        steps_json="[]",
        started_at=now,
    )
    db.add(execution)
    db.commit()
    db.refresh(execution)

    last_triggered = _ensure_utc(rule.last_triggered_at)
    if (
        not dry_run
        and last_triggered is not None
        and rule.cooldown_seconds > 0
        and (now - last_triggered).total_seconds() < rule.cooldown_seconds
    ):
        steps.append(
            {
                "step": "cooldown_check",
                "status": "skipped",
                "detail": f"Rule in cooldown ({rule.cooldown_seconds}s)",
                "timestamp": _utcnow().isoformat(),
            }
        )
        execution.status = "skipped"
        execution.steps_json = json.dumps(steps)
        execution.finished_at = _utcnow()
        db.commit()
        db.refresh(execution)
        return execution

    waiting_approval = False
    failed = False
    err_msg: Optional[str] = None
    incident_id: Optional[str] = payload.get("incident_id")
    project_id = event.project_id or rule.project_id

    for action in actions:
        ts = _utcnow().isoformat()
        try:
            if action == "collect_evidence":
                if incident_id and not dry_run:
                    db.add(
                        IncidentEvidence(
                            incident_id=incident_id,
                            evidence_type="automation_context",
                            source=event.source,
                            content_json=json.dumps(payload),
                        )
                    )
                    db.commit()
                steps.append(
                    {
                        "step": action,
                        "status": "completed",
                        "detail": "Attached event context evidence"
                        if incident_id
                        else "Collected event payload snapshot",
                        "timestamp": ts,
                    }
                )
            elif action == "run_ai_rca":
                if incident_id and not dry_run:
                    inc = db.query(Incident).filter(Incident.id == incident_id).first()
                    if inc:
                        analysis = OllamaAnalyzerService().analyze_incident(
                            db=db, incident=inc, actor_id=actor_user_id
                        )
                        detail = (
                            f"AI RCA status={analysis.status}, confidence={analysis.confidence}"
                        )
                    else:
                        detail = "Incident not found; skipped AI RCA"
                else:
                    detail = "Dry-run AI RCA simulation" if dry_run else "No incident_id in payload"
                steps.append({"step": action, "status": "completed", "detail": detail, "timestamp": ts})
            elif action == "notify_owner":
                if project_id and not dry_run:
                    notify_project_owner(
                        db=db,
                        project_id=project_id,
                        title=f"Automation: {rule.name}",
                        message=f"Event {event.event_type} processed by rule '{rule.name}'.",
                        severity="warning",
                        category="automation",
                        resource_type="automation_rule",
                        resource_id=rule.id,
                    )
                steps.append(
                    {
                        "step": action,
                        "status": "completed",
                        "detail": "Dry-run notification" if dry_run else "Owner notification queued",
                        "timestamp": ts,
                    }
                )
            elif action == "propose_recovery":
                settings = get_settings()
                if settings.RECOVERY_EMERGENCY_DISABLE:
                    steps.append(
                        {
                            "step": action,
                            "status": "skipped",
                            "detail": "RECOVERY_EMERGENCY_DISABLE is enabled",
                            "timestamp": ts,
                        }
                    )
                    continue
                target_resource = str(
                    payload.get("target_resource")
                    or payload.get("application_name")
                    or payload.get("container_name")
                    or "demo-app"
                )
                if dry_run:
                    steps.append(
                        {
                            "step": action,
                            "status": "completed",
                            "detail": f"Dry-run: would propose restart_application for {target_resource}",
                            "timestamp": ts,
                        }
                    )
                elif project_id:
                    req_obj = RecoveryRequest(
                        project_id=project_id,
                        incident_id=incident_id,
                        application_id=payload.get("application_id"),
                        action_type="restart_application",
                        target_resource=target_resource,
                        parameters_json=json.dumps({"source": "automation_engine", "rule_id": rule.id}),
                        requested_by_id=actor_user_id or rule.created_by_id or "system",
                        requires_approval=True,
                        dry_run=False,
                        approval_status="pending",
                        execution_status="pending",
                    )
                    db.add(req_obj)
                    db.commit()
                    waiting_approval = True
                    steps.append(
                        {
                            "step": action,
                            "status": "waiting_approval",
                            "detail": f"Created recovery request {req_obj.id} awaiting human approval",
                            "timestamp": ts,
                        }
                    )
                else:
                    steps.append(
                        {
                            "step": action,
                            "status": "skipped",
                            "detail": "No project_id available for recovery request",
                            "timestamp": ts,
                        }
                    )
        except Exception as exc:
            failed = True
            err_msg = str(exc)
            steps.append(
                {
                    "step": action,
                    "status": "failed",
                    "detail": err_msg,
                    "timestamp": ts,
                }
            )
            break

    if not dry_run:
        rule.last_triggered_at = _utcnow()
    execution.steps_json = json.dumps(steps)
    execution.error_message = err_msg
    execution.status = "failed" if failed else ("waiting_approval" if waiting_approval else "completed")
    execution.finished_at = _utcnow()

    db.add(
        AuditLog(
            user_id=actor_user_id,
            action="automation_executed",
            resource_type="automation_rule",
            resource_id=rule.id,
            details=f"status={execution.status}, dry_run={dry_run}",
        )
    )
    db.commit()
    db.refresh(execution)
    return execution


def emit_and_process_event(
    db: Session,
    event_type: str,
    source: str,
    payload: Dict[str, Any],
    project_id: Optional[str] = None,
    dedupe_key: Optional[str] = None,
    dry_run: bool = False,
    actor_user_id: Optional[str] = None,
) -> tuple[AutomationEvent, List[AutomationExecution]]:
    """Persist an automation event, enforce dedupe/emergency-stop, and run matching rules."""
    ensure_default_automation_setup(db)
    now = _utcnow()

    if dedupe_key and not dry_run:
        recent = (
            db.query(AutomationEvent)
            .filter(
                AutomationEvent.dedupe_key == dedupe_key,
                AutomationEvent.status.in_(["pending", "processed"]),
            )
            .order_by(AutomationEvent.created_at.desc())
            .first()
        )
        if recent and (now - _ensure_utc(recent.created_at)).total_seconds() < 60:
            skipped_ev = AutomationEvent(
                project_id=project_id,
                event_type=event_type,
                dedupe_key=dedupe_key,
                source=source,
                payload_json=json.dumps(payload),
                status="skipped",
                error_message="Deduplicated recent identical event",
                processed_at=now,
            )
            db.add(skipped_ev)
            db.commit()
            db.refresh(skipped_ev)
            return skipped_ev, []

    event = AutomationEvent(
        project_id=project_id,
        event_type=event_type,
        dedupe_key=dedupe_key,
        source=source,
        payload_json=json.dumps(payload),
        status="pending",
    )
    db.add(event)
    db.commit()
    db.refresh(event)

    control = get_automation_control(db)
    if (control.emergency_stop or control.global_paused) and not dry_run:
        event.status = "skipped"
        event.error_message = (
            "Global emergency stop active" if control.emergency_stop else "Global automation paused"
        )
        event.processed_at = _utcnow()
        db.commit()
        db.refresh(event)
        return event, []

    rules = (
        db.query(AutomationRule)
        .filter(
            AutomationRule.trigger_event == event_type,
            AutomationRule.enabled.is_(True),
            AutomationRule.paused.is_(False),
        )
        .all()
    )

    executions: List[AutomationExecution] = []
    for rule in rules:
        if rule.project_id is not None and rule.project_id != project_id:
            continue
        conditions = json.loads(rule.conditions_json or "{}")
        if not _conditions_match(conditions, payload):
            continue
        executions.append(
            _execute_rule(
                db=db,
                rule=rule,
                event=event,
                payload=payload,
                dry_run=dry_run,
                actor_user_id=actor_user_id,
            )
        )

    event.status = "processed"
    event.processed_at = _utcnow()
    db.commit()
    db.refresh(event)
    return event, executions


def run_scheduled_job(db: Session, job: ScheduledJob) -> ScheduledJob:
    """Execute a scheduled job with DB-level concurrency lock."""
    if job.is_running:
        return job
    job.is_running = True
    db.commit()

    now = _utcnow()
    try:
        if job.job_type == "health_check":
            apps = db.query(Application).filter(Application.health_check_url.isnot(None)).all()
            for app in apps:
                check_application_health(db=db, application=app)
        elif job.job_type == "k8s_check":
            pods_res = KubernetesService().list_pods(namespace=get_settings().K8S_NAMESPACE)
            if pods_res.available:
                for pod in pods_res.pods:
                    if not pod.ready or pod.restart_count > 3:
                        emit_and_process_event(
                            db=db,
                            event_type="k8s_pod_failed",
                            source="scheduler",
                            payload={
                                "pod_name": pod.name,
                                "namespace": pod.namespace,
                                "phase": pod.phase,
                                "restart_count": pod.restart_count,
                                "target_resource": pod.name,
                            },
                            project_id=job.project_id,
                            dedupe_key=f"k8s_pod_failed:{pod.namespace}:{pod.name}",
                        )
        elif job.job_type == "stale_incident_check":
            cutoff = now - timedelta(hours=24)
            stale = (
                db.query(Incident)
                .filter(
                    Incident.status.in_(["Detected", "Investigating", "Identified"]),
                    Incident.first_detected_at < cutoff,
                )
                .all()
            )
            for inc in stale:
                db.add(
                    IncidentEvent(
                        incident_id=inc.id,
                        event_type="stale_reminder",
                        message="Incident open > 24h flagged by scheduled automation.",
                    )
                )
            db.commit()
        elif job.job_type in {"daily_summary", "weekly_report"}:
            open_count = db.query(Incident).filter(Incident.status != "Resolved").count()
            logger.info("Scheduled %s completed: %s unresolved incidents", job.job_type, open_count)

        job.last_status = "completed"
        job.last_error = None
    except Exception as exc:
        job.last_status = "failed"
        job.last_error = str(exc)
    finally:
        job.is_running = False
        job.last_run_at = _utcnow()
        job.next_run_at = _utcnow() + timedelta(seconds=job.interval_seconds)
        db.commit()
        db.refresh(job)
    return job


def run_due_scheduled_jobs(db: Session) -> int:
    """Run all enabled scheduled jobs whose next_run_at is due."""
    ensure_default_automation_setup(db)
    control = get_automation_control(db)
    if control.emergency_stop or control.global_paused:
        return 0

    now = _utcnow()
    jobs = (
        db.query(ScheduledJob)
        .filter(ScheduledJob.enabled.is_(True), ScheduledJob.is_running.is_(False))
        .all()
    )
    ran = 0
    for job in jobs:
        next_run = _ensure_utc(job.next_run_at)
        if next_run is None or next_run <= now:
            run_scheduled_job(db, job)
            ran += 1
    return ran
