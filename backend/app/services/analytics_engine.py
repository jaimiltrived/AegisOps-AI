from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.cicd_security import Deployment, SecurityScan
from app.models.incident import Incident
from app.models.monitoring import Alert, Application, MetricSnapshot, Project
from app.models.recovery import RecoveryExecution, RecoveryRequest
from app.schemas.analytics import (
    CostAssumptions,
    CostEstimateResponse,
    ReliabilityFormulaDoc,
    ReliabilityReportResponse,
    ReportsOverviewResponse,
    ResourceIntelligenceResponse,
    ResourceTrendPoint,
    TargetResourceSummary,
)


def _avg(values: List[float]) -> Optional[float]:
    if not values:
        return None
    return round(sum(values) / len(values), 2)


def compute_resource_intelligence(
    db: Session,
    window_hours: int = 24,
    project_id: Optional[str] = None,
) -> ResourceIntelligenceResponse:
    """Aggregate real MetricSnapshot rows. Missing telemetry remains None (distinct from 0.0)."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=window_hours)

    query = db.query(MetricSnapshot).filter(MetricSnapshot.recorded_at >= cutoff)
    if project_id:
        app_ids = [
            a.id for a in db.query(Application.id).filter(Application.project_id == project_id).all()
        ]
        if app_ids:
            query = query.filter(MetricSnapshot.application_id.in_(app_ids))
        else:
            return ResourceIntelligenceResponse(
                window_hours=window_hours,
                telemetry_available=False,
                total_snapshots=0,
                notes="No applications registered in this project yet.",
            )

    snapshots = query.order_by(MetricSnapshot.recorded_at.asc()).all()
    if not snapshots:
        return ResourceIntelligenceResponse(
            window_hours=window_hours,
            telemetry_available=False,
            total_snapshots=0,
            notes="No MetricSnapshot telemetry recorded in the selected time window.",
        )

    cpu_vals: List[float] = []
    mem_vals: List[float] = []
    storage_vals: List[float] = []
    cpu_trends: List[ResourceTrendPoint] = []
    mem_trends: List[ResourceTrendPoint] = []
    storage_trends: List[ResourceTrendPoint] = []
    by_target: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))

    for snap in snapshots:
        by_target[snap.target_name][snap.metric_name].append(snap.metric_value)
        pt = ResourceTrendPoint(
            recorded_at=snap.recorded_at,
            target_name=snap.target_name,
            value=snap.metric_value,
            unit=snap.unit,
        )
        if snap.metric_name == "cpu_percent":
            cpu_vals.append(snap.metric_value)
            cpu_trends.append(pt)
        elif snap.metric_name == "memory_percent":
            mem_vals.append(snap.metric_value)
            mem_trends.append(pt)
        elif snap.metric_name in ("storage_percent", "disk_percent"):
            storage_vals.append(snap.metric_value)
            storage_trends.append(pt)

    targets: List[TargetResourceSummary] = []
    for target_name, metrics_map in by_target.items():
        t_cpu = _avg(metrics_map.get("cpu_percent", []))
        t_mem = _avg(metrics_map.get("memory_percent", []))
        t_sto = _avg(metrics_map.get("storage_percent", []) or metrics_map.get("disk_percent", []))
        sample_count = sum(len(v) for v in metrics_map.values())

        if t_cpu is None and t_mem is None:
            classification = "no_telemetry"
            rec = "Only non-CPU/memory telemetry recorded; collect CPU/RAM metrics for sizing."
        elif (t_cpu is not None and t_cpu < 5.0) and (t_mem is not None and t_mem < 15.0):
            classification = "idle"
            rec = f"Target '{target_name}' appears idle (CPU {t_cpu}%, Mem {t_mem}%). Consider scaling down."
        elif (t_cpu is not None and t_cpu < 20.0) or (t_mem is not None and t_mem < 25.0):
            classification = "over_provisioned"
            rec = f"Target '{target_name}' has low average utilization; evaluate reducing allocated limits."
        elif (t_cpu is not None and t_cpu > 85.0) or (t_mem is not None and t_mem > 85.0):
            classification = "high_utilization"
            rec = f"Target '{target_name}' is near capacity; monitor for scaling or threshold alerts."
        else:
            classification = "normal"
            rec = "Utilization is within normal operating range."

        targets.append(
            TargetResourceSummary(
                target_name=target_name,
                cpu_avg_percent=t_cpu,
                memory_avg_percent=t_mem,
                storage_avg_percent=t_sto,
                sample_count=sample_count,
                classification=classification,
                recommendation=rec,
            )
        )

    return ResourceIntelligenceResponse(
        window_hours=window_hours,
        telemetry_available=True,
        cpu_avg_percent=_avg(cpu_vals),
        memory_avg_percent=_avg(mem_vals),
        storage_avg_percent=_avg(storage_vals),
        total_snapshots=len(snapshots),
        cpu_trends=cpu_trends[-50:],
        memory_trends=mem_trends[-50:],
        storage_trends=storage_trends[-50:],
        targets=targets,
        notes="Computed strictly from recorded MetricSnapshot rows. Missing metrics are reported as null.",
    )


def compute_cost_estimate(
    resource_summary: ResourceIntelligenceResponse,
    assumptions: CostAssumptions,
) -> CostEstimateResponse:
    """Estimate monthly local infrastructure cost using configurable pricing assumptions."""
    hours_per_month = 730.0
    disclaimer = (
        "ESTIMATED LOCAL RESOURCE COST ONLY: Calculated from configurable unit-rate assumptions "
        "and recorded telemetry. Not actual cloud provider billing."
    )

    if not resource_summary.telemetry_available:
        return CostEstimateResponse(
            disclaimer=disclaimer,
            assumptions=assumptions,
            recommendations=["Collect CPU, memory, and storage telemetry to compute utilization-weighted cost estimates."],
        )

    cpu_monthly = None
    if resource_summary.cpu_avg_percent is not None:
        cpu_util = max(0.05, resource_summary.cpu_avg_percent / 100.0)
        cpu_monthly = round(assumptions.assumed_cpu_cores * assumptions.cpu_hourly_rate_usd * hours_per_month * cpu_util, 2)

    mem_monthly = None
    if resource_summary.memory_avg_percent is not None:
        mem_util = max(0.05, resource_summary.memory_avg_percent / 100.0)
        mem_monthly = round(assumptions.assumed_memory_gb * assumptions.memory_gb_hourly_rate_usd * hours_per_month * mem_util, 2)

    storage_monthly = round(assumptions.assumed_storage_gb * assumptions.storage_gb_monthly_rate_usd, 2)

    parts = [v for v in (cpu_monthly, mem_monthly, storage_monthly) if v is not None]
    total_monthly = round(sum(parts), 2) if parts else None

    idle_or_over = [t for t in resource_summary.targets if t.classification in ("idle", "over_provisioned")]
    savings = round((total_monthly or 0.0) * 0.25, 2) if idle_or_over and total_monthly else 0.0

    recs = [t.recommendation for t in idle_or_over]
    if not recs:
        recs.append("No idle or over-provisioned targets detected in the current window.")

    return CostEstimateResponse(
        disclaimer=disclaimer,
        assumptions=assumptions,
        estimated_cpu_monthly_usd=cpu_monthly,
        estimated_memory_monthly_usd=mem_monthly,
        estimated_storage_monthly_usd=storage_monthly,
        estimated_total_monthly_usd=total_monthly,
        potential_monthly_savings_usd=savings,
        recommendations=recs,
    )


def compute_reliability_report(
    db: Session,
    window_start: datetime,
    window_end: datetime,
    owner_id: Optional[str] = None,
) -> ReliabilityReportResponse:
    """Compute MTTD, MTTR, Deployment Success Rate, Recovery Success Rate, and Effectiveness."""
    inc_q = db.query(Incident).join(Project, Incident.project_id == Project.id).filter(
        Incident.first_detected_at >= window_start,
        Incident.first_detected_at <= window_end,
    )
    dep_q = db.query(Deployment).join(Project, Deployment.project_id == Project.id).filter(
        Deployment.deployed_at >= window_start,
        Deployment.deployed_at <= window_end,
    )
    exec_q = (
        db.query(RecoveryExecution)
        .join(RecoveryRequest, RecoveryExecution.request_id == RecoveryRequest.id)
        .join(Project, RecoveryRequest.project_id == Project.id)
        .filter(
            RecoveryExecution.started_at >= window_start,
            RecoveryExecution.started_at <= window_end,
        )
    )
    if owner_id:
        inc_q = inc_q.filter(Project.owner_id == owner_id)
        dep_q = dep_q.filter(Project.owner_id == owner_id)
        exec_q = exec_q.filter(Project.owner_id == owner_id)

    incidents = inc_q.all()
    deployments = dep_q.all()
    executions = exec_q.all()

    # MTTD: mean (incident.first_detected_at - alert.triggered_at) for alert-linked incidents
    mttd_samples: List[float] = []
    mttr_samples: List[float] = []
    resolved_count = 0

    for inc in incidents:
        if inc.alert_id:
            alert = db.query(Alert).filter(Alert.id == inc.alert_id).first()
            if alert:
                det_ts = inc.first_detected_at.replace(tzinfo=timezone.utc) if inc.first_detected_at.tzinfo is None else inc.first_detected_at
                trig_ts = alert.triggered_at.replace(tzinfo=timezone.utc) if alert.triggered_at.tzinfo is None else alert.triggered_at
                delta = (det_ts - trig_ts).total_seconds()
                if delta >= 0:
                    mttd_samples.append(delta)
        if inc.resolved_at:
            resolved_count += 1
            det_ts = inc.first_detected_at.replace(tzinfo=timezone.utc) if inc.first_detected_at.tzinfo is None else inc.first_detected_at
            res_ts = inc.resolved_at.replace(tzinfo=timezone.utc) if inc.resolved_at.tzinfo is None else inc.resolved_at
            delta = (res_ts - det_ts).total_seconds()
            if delta >= 0:
                mttr_samples.append(delta)

    days = max((window_end - window_start).total_seconds() / 86400.0, 1.0)
    incident_freq = round(len(incidents) / days, 2)

    succ_deps = sum(1 for d in deployments if d.build_status == "success" and d.deployment_status in ("deployed", "verified"))
    dep_rate = round((succ_deps / len(deployments)) * 100.0, 2) if deployments else None

    non_dry_execs = [e for e in executions if e.status != "dry_run_passed"]
    succ_execs = sum(1 for e in non_dry_execs if e.status == "succeeded")
    rec_rate = round((succ_execs / len(non_dry_execs)) * 100.0, 2) if non_dry_execs else None

    verified_healthy = sum(1 for e in non_dry_execs if e.status == "succeeded" and e.verification_status == "healthy")
    rec_eff = round((verified_healthy / len(non_dry_execs)) * 100.0, 2) if non_dry_execs else None

    formulas = [
        ReliabilityFormulaDoc(
            metric="MTTD",
            formula="mean(incident.first_detected_at - alert.triggered_at) in seconds",
            missing_data_rule="Returns null when no alert-linked incidents exist in the window.",
        ),
        ReliabilityFormulaDoc(
            metric="MTTR",
            formula="mean(incident.resolved_at - incident.first_detected_at) in seconds",
            missing_data_rule="Returns null when no resolved incidents exist in the window.",
        ),
        ReliabilityFormulaDoc(
            metric="Deployment Success Rate",
            formula="(successful_deployments / total_deployments) * 100",
            missing_data_rule="Returns null when total_deployments == 0.",
        ),
        ReliabilityFormulaDoc(
            metric="Recovery Success Rate",
            formula="(succeeded_executions / total_non_dry_run_executions) * 100",
            missing_data_rule="Returns null when no non-dry-run recovery executions exist.",
        ),
        ReliabilityFormulaDoc(
            metric="Recovery Effectiveness",
            formula="(executions_with_healthy_post_check / total_non_dry_run_executions) * 100",
            missing_data_rule="Returns null when no non-dry-run recovery executions exist.",
        ),
    ]

    return ReliabilityReportResponse(
        window_start=window_start,
        window_end=window_end,
        total_incidents=len(incidents),
        resolved_incidents=resolved_count,
        mttd_seconds=_avg(mttd_samples),
        mttr_seconds=_avg(mttr_samples),
        incident_frequency_per_day=incident_freq,
        total_deployments=len(deployments),
        successful_deployments=succ_deps,
        deployment_success_rate_percent=dep_rate,
        total_recovery_executions=len(non_dry_execs),
        successful_recovery_executions=succ_execs,
        recovery_success_rate_percent=rec_rate,
        recovery_effectiveness_percent=rec_eff,
        formulas=formulas,
    )


def compute_reports_overview(
    db: Session,
    window_start: datetime,
    window_end: datetime,
    owner_id: Optional[str] = None,
) -> ReportsOverviewResponse:
    proj_q = db.query(Project).filter(Project.is_archived.is_(False))
    app_q = db.query(Application).join(Project, Application.project_id == Project.id)
    inc_q = db.query(Incident).join(Project, Incident.project_id == Project.id)
    dep_q = db.query(Deployment).join(Project, Deployment.project_id == Project.id)
    scan_q = db.query(SecurityScan).join(Project, SecurityScan.project_id == Project.id)

    if owner_id:
        proj_q = proj_q.filter(Project.owner_id == owner_id)
        app_q = app_q.filter(Project.owner_id == owner_id)
        inc_q = inc_q.filter(Project.owner_id == owner_id)
        dep_q = dep_q.filter(Project.owner_id == owner_id)
        scan_q = scan_q.filter(Project.owner_id == owner_id)

    return ReportsOverviewResponse(
        total_projects=proj_q.count(),
        total_applications=app_q.count(),
        total_incidents=inc_q.count(),
        open_incidents=inc_q.filter(Incident.status.notin_(("Resolved", "Closed"))).count(),
        total_deployments=dep_q.count(),
        total_security_scans=scan_q.count(),
        reliability=compute_reliability_report(db, window_start, window_end, owner_id=owner_id),
    )
