from datetime import datetime, timedelta, timezone
import json
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.cicd_security import Deployment, SecurityScan, Vulnerability
from app.models.incident import Incident, IncidentEvidence
from app.models.monitoring import Alert, AlertRule, Application, MetricSnapshot, Project
from app.models.recovery import RecoveryRequest
from app.schemas.analytics import CostAssumptions
from app.schemas.ai import (
    AIAlertTuningResponse,
    AICapacityAdvisorResponse,
    AICopilotResponse,
    AIDeploymentRiskResponse,
    AILogSummaryResponse,
    AIPostmortemResponse,
    AIReliabilityBriefResponse,
    AIRunbookResponse,
    AISecurityPriorityItem,
    AISecurityTriageResponse,
)
from app.services.ai_analyzer import _build_evidence_context
from app.services.analytics_engine import (
    compute_cost_estimate,
    compute_reliability_report,
    compute_resource_intelligence,
)
from app.services.loki_client import LokiService


class AISREToolsService:
    """Evidence-grounded AI SRE tools backed by local Ollama inference."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None,
    ):
        settings = get_settings()
        self.base_url = (base_url or settings.OLLAMA_URL).rstrip("/")
        self.model = model or settings.OLLAMA_MODEL
        self.timeout = timeout or settings.OLLAMA_TIMEOUT_SECONDS

    def _invoke_json_prompt(self, prompt: str) -> tuple[Optional[Dict[str, Any]], Optional[str]]:
        try:
            with httpx.Client(timeout=self.timeout) as client:
                res = client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False,
                        "format": "json",
                    },
                )
                res.raise_for_status()
                raw = res.json().get("response", "")
        except Exception as exc:
            return None, f"Ollama unavailable: {exc}"

        try:
            parsed = json.loads(raw)
            if not isinstance(parsed, dict):
                return None, "Model returned non-object JSON"
            return parsed, None
        except Exception as exc:
            return None, f"Invalid JSON output from model: {exc}"

    def copilot_qa(
        self,
        db: Session,
        question: str,
        project: Optional[Project] = None,
        incident: Optional[Incident] = None,
    ) -> AICopilotResponse:
        context: Dict[str, Any] = {"question": question}
        if incident:
            context["incident_context"] = _build_evidence_context(db, incident)
        elif project:
            apps = db.query(Application).filter(Application.project_id == project.id).limit(10).all()
            incidents = (
                db.query(Incident)
                .filter(Incident.project_id == project.id)
                .order_by(Incident.first_detected_at.desc())
                .limit(5)
                .all()
            )
            alerts = (
                db.query(Alert)
                .filter(Alert.project_id == project.id)
                .order_by(Alert.triggered_at.desc())
                .limit(10)
                .all()
            )
            context["project"] = {"id": project.id, "name": project.name}
            context["applications"] = [
                {"name": a.name, "status": a.status, "env": a.environment} for a in apps
            ]
            context["recent_incidents"] = [
                {"id": i.id, "title": i.title, "severity": i.severity, "status": i.status}
                for i in incidents
            ]
            context["recent_alerts"] = [
                {"title": al.title, "severity": al.severity, "status": al.status}
                for al in alerts
            ]

        prompt = (
            "You are AegisOps AI SRE Copilot. Answer the user's question using ONLY the verified database context below. "
            "Do not invent metrics, logs, or actions. Respond strictly in JSON:\n"
            '{"answer": "...", "cited_records": ["..."], "confidence": 0.0-1.0, "limitations": "..."}\n\n'
            f"CONTEXT:\n{json.dumps(context, indent=2)}"
        )
        parsed, err = self._invoke_json_prompt(prompt)
        if err or not parsed:
            return AICopilotResponse(
                status="unavailable",
                model_name=self.model,
                error_message=err,
            )
        return AICopilotResponse(
            status="completed",
            model_name=self.model,
            answer=str(parsed.get("answer", "")),
            cited_records=[str(x) for x in parsed.get("cited_records", [])],
            confidence=parsed.get("confidence"),
            limitations=parsed.get("limitations"),
        )

    def generate_postmortem(self, db: Session, incident: Incident) -> AIPostmortemResponse:
        context = _build_evidence_context(db, incident)
        events = [
            {"type": ev.event_type, "message": ev.message, "at": ev.created_at.isoformat()}
            for ev in incident.events[:20]
        ]
        recoveries = (
            db.query(RecoveryRequest)
            .filter(RecoveryRequest.incident_id == incident.id)
            .all()
        )
        context["timeline_events"] = events
        context["recovery_requests"] = [
            {
                "action": r.action_type,
                "target": r.target_resource,
                "approval": r.approval_status,
                "execution": r.execution_status,
            }
            for r in recoveries
        ]

        prompt = (
            "Generate a factual SRE Incident Postmortem from ONLY the verified incident context below. "
            "Respond strictly in JSON:\n"
            "{\n"
            '  "title": "...",\n'
            '  "executive_summary": "...",\n'
            '  "root_cause": "...",\n'
            '  "timeline_summary": ["..."],\n'
            '  "recovery_actions_taken": ["..."],\n'
            '  "action_items": ["..."]\n'
            "}\n\n"
            f"INCIDENT CONTEXT:\n{json.dumps(context, indent=2)}"
        )
        parsed, err = self._invoke_json_prompt(prompt)
        if err or not parsed:
            return AIPostmortemResponse(
                status="unavailable",
                model_name=self.model,
                incident_id=incident.id,
                error_message=err,
            )

        title = str(parsed.get("title") or f"Postmortem: {incident.title}")
        exec_sum = str(parsed.get("executive_summary", ""))
        root_cause = str(parsed.get("root_cause", ""))
        timeline = [str(x) for x in parsed.get("timeline_summary", [])]
        rec_taken = [str(x) for x in parsed.get("recovery_actions_taken", [])]
        action_items = [str(x) for x in parsed.get("action_items", [])]

        md_lines = [
            f"# {title}",
            "",
            f"**Incident ID:** `{incident.id}`  ",
            f"**Severity:** {incident.severity} | **Status:** {incident.status}",
            "",
            "## Executive Summary",
            exec_sum,
            "",
            "## Root Cause",
            root_cause,
            "",
            "## Timeline",
            *[f"- {t}" for t in timeline],
            "",
            "## Recovery Actions Taken",
            *([f"- {r}" for r in rec_taken] or ["- None recorded"]),
            "",
            "## Follow-up Action Items",
            *([f"- [ ] {a}" for a in action_items] or ["- None"]),
        ]

        return AIPostmortemResponse(
            status="completed",
            model_name=self.model,
            incident_id=incident.id,
            title=title,
            executive_summary=exec_sum,
            root_cause=root_cause,
            timeline_summary=timeline,
            recovery_actions_taken=rec_taken,
            action_items=action_items,
            markdown_report="\n".join(md_lines),
        )

    def summarize_logs(
        self,
        db: Session,
        project: Project,
        incident: Optional[Incident] = None,
        query: Optional[str] = None,
        limit: int = 25,
    ) -> AILogSummaryResponse:
        log_entries: List[Dict[str, Any]] = []
        if incident:
            evs = (
                db.query(IncidentEvidence)
                .filter(IncidentEvidence.incident_id == incident.id)
                .order_by(IncidentEvidence.collected_at.desc())
                .limit(limit)
                .all()
            )
            for ev in evs:
                log_entries.append(
                    {"source": ev.source, "type": ev.evidence_type, "payload": ev.payload_json[:800]}
                )

        if query:
            loki_res = LokiService().query_logs(logql=query, limit=limit)
            if loki_res.available:
                for entry in loki_res.entries[:limit]:
                    log_entries.append(
                        {"source": "loki", "timestamp": entry.timestamp, "line": entry.line}
                    )

        if not log_entries:
            snaps = (
                db.query(MetricSnapshot)
                .order_by(MetricSnapshot.recorded_at.desc())
                .limit(10)
                .all()
            )
            for s in snaps:
                log_entries.append(
                    {"source": s.source, "metric": s.metric_name, "value": s.metric_value}
                )

        prompt = (
            "Analyze ONLY these recorded logs/evidence entries for anomalies and recurring error patterns. "
            "Respond strictly in JSON:\n"
            '{"summary": "...", "anomalies": ["..."], "affected_components": ["..."], "recommended_checks": ["..."]}\n\n'
            f"ENTRIES ({len(log_entries)}):\n{json.dumps(log_entries, indent=2)}"
        )
        parsed, err = self._invoke_json_prompt(prompt)
        if err or not parsed:
            return AILogSummaryResponse(
                status="unavailable",
                model_name=self.model,
                total_entries_analyzed=len(log_entries),
                error_message=err,
            )
        return AILogSummaryResponse(
            status="completed",
            model_name=self.model,
            total_entries_analyzed=len(log_entries),
            summary=str(parsed.get("summary", "")),
            anomalies=[str(x) for x in parsed.get("anomalies", [])],
            affected_components=[str(x) for x in parsed.get("affected_components", [])],
            recommended_checks=[str(x) for x in parsed.get("recommended_checks", [])],
        )

    def triage_security(
        self,
        db: Session,
        project: Project,
        scan_id: Optional[str] = None,
    ) -> AISecurityTriageResponse:
        q = db.query(SecurityScan).filter(SecurityScan.project_id == project.id)
        if scan_id:
            q = q.filter(SecurityScan.id == scan_id)
        scan = q.order_by(SecurityScan.scanned_at.desc()).first()
        if not scan:
            return AISecurityTriageResponse(
                status="unavailable",
                model_name=self.model,
                error_message="No security scan found for this project.",
            )

        vulns = (
            db.query(Vulnerability)
            .filter(Vulnerability.scan_id == scan.id)
            .limit(25)
            .all()
        )
        vuln_data = [
            {
                "vulnerability_id": v.vulnerability_id,
                "package_name": v.package_name,
                "installed_version": v.installed_version,
                "fixed_version": v.fixed_version,
                "severity": v.severity,
                "title": v.title,
            }
            for v in vulns
        ]
        prompt = (
            "You are a DevSecOps engineer. Prioritize ONLY the vulnerabilities listed below. "
            "Respond strictly in JSON:\n"
            '{"risk_summary": "...", "priority_items": [{"vulnerability_id": "...", "package_name": "...", "severity": "...", "recommendation": "..."}], "limitations": "..."}\n\n'
            f"SCAN ({scan.target}):\n{json.dumps(vuln_data, indent=2)}"
        )
        parsed, err = self._invoke_json_prompt(prompt)
        if err or not parsed:
            return AISecurityTriageResponse(
                status="unavailable",
                model_name=self.model,
                scan_id=scan.id,
                error_message=err,
            )

        items: List[AISecurityPriorityItem] = []
        for raw_item in parsed.get("priority_items", []):
            try:
                items.append(AISecurityPriorityItem(**raw_item))
            except Exception:
                continue

        return AISecurityTriageResponse(
            status="completed",
            model_name=self.model,
            scan_id=scan.id,
            risk_summary=str(parsed.get("risk_summary", "")),
            priority_items=items,
            limitations=parsed.get("limitations"),
        )

    def generate_runbook(
        self,
        db: Session,
        project: Project,
        incident: Optional[Incident] = None,
        scenario: Optional[str] = None,
    ) -> AIRunbookResponse:
        context: Dict[str, Any] = {
            "project": project.name,
            "scenario": scenario or (incident.title if incident else "Service degradation triage"),
        }
        if incident:
            context["incident"] = _build_evidence_context(db, incident)

        prompt = (
            "Generate a safe, advisory SRE Runbook (SOP) for the context below. "
            "Do not output destructive or unverified shell commands. Respond strictly in JSON:\n"
            '{"title": "...", "prechecks": ["..."], "steps": ["..."], "verification_checks": ["..."], "rollback_steps": ["..."], "safety_warnings": "..."}\n\n'
            f"CONTEXT:\n{json.dumps(context, indent=2)}"
        )
        parsed, err = self._invoke_json_prompt(prompt)
        if err or not parsed:
            return AIRunbookResponse(
                status="unavailable",
                model_name=self.model,
                error_message=err,
            )
        return AIRunbookResponse(
            status="completed",
            model_name=self.model,
            title=str(parsed.get("title", "SRE Runbook")),
            prechecks=[str(x) for x in parsed.get("prechecks", [])],
            steps=[str(x) for x in parsed.get("steps", [])],
            verification_checks=[str(x) for x in parsed.get("verification_checks", [])],
            rollback_steps=[str(x) for x in parsed.get("rollback_steps", [])],
            safety_warnings=parsed.get("safety_warnings"),
        )

    def analyze_deployment_risk(
        self,
        db: Session,
        project: Project,
        deployment_id: Optional[str] = None,
    ) -> AIDeploymentRiskResponse:
        q = db.query(Deployment).filter(Deployment.project_id == project.id)
        if deployment_id:
            q = q.filter(Deployment.id == deployment_id)
        deployments = q.order_by(Deployment.deployed_at.desc()).limit(10).all()
        open_incidents = (
            db.query(Incident)
            .filter(Incident.project_id == project.id, Incident.status.notin_(("Resolved", "Closed")))
            .count()
        )
        context = {
            "project": project.name,
            "open_incidents_count": open_incidents,
            "recent_deployments": [
                {
                    "id": d.id,
                    "repository": d.repository,
                    "branch": d.branch,
                    "image_tag": d.image_tag,
                    "environment": d.environment,
                    "build_status": d.build_status,
                    "deployment_status": d.deployment_status,
                    "health_verified": d.health_verified,
                }
                for d in deployments
            ],
        }
        prompt = (
            "Evaluate deployment risk using ONLY the verified deployment and incident history below. "
            "Respond strictly in JSON:\n"
            '{"risk_score": 0-100, "risk_level": "Low|Medium|High|Critical", "summary": "...", "risk_factors": ["..."], "pre_deploy_checks": ["..."], "rollback_readiness": "..."}\n\n'
            f"CONTEXT:\n{json.dumps(context, indent=2)}"
        )
        parsed, err = self._invoke_json_prompt(prompt)
        if err or not parsed:
            return AIDeploymentRiskResponse(status="unavailable", model_name=self.model, error_message=err)
        raw_score = parsed.get("risk_score")
        score = int(raw_score) if isinstance(raw_score, (int, float)) else None
        if score is not None:
            score = max(0, min(100, score))
        return AIDeploymentRiskResponse(
            status="completed",
            model_name=self.model,
            risk_score=score,
            risk_level=str(parsed.get("risk_level", "Medium")),
            summary=str(parsed.get("summary", "")),
            risk_factors=[str(x) for x in parsed.get("risk_factors", [])],
            pre_deploy_checks=[str(x) for x in parsed.get("pre_deploy_checks", [])],
            rollback_readiness=parsed.get("rollback_readiness"),
        )

    def advise_capacity_and_cost(
        self,
        db: Session,
        project: Project,
        window_hours: int = 24,
    ) -> AICapacityAdvisorResponse:
        res_intel = compute_resource_intelligence(db=db, window_hours=window_hours, project_id=project.id)
        cost_est = compute_cost_estimate(res_intel, CostAssumptions())
        context = {
            "project": project.name,
            "resource_intelligence": res_intel.model_dump(mode="json"),
            "cost_estimates": cost_est.model_dump(mode="json"),
        }
        prompt = (
            "You are a FinOps & SRE Capacity Advisor. Analyze ONLY the verified utilization and local cost estimates below. "
            "Never represent estimates as cloud billing. Respond strictly in JSON:\n"
            '{"summary": "...", "rightsizing_recommendations": ["..."], "estimated_monthly_savings_note": "...", "limitations": "..."}\n\n'
            f"CONTEXT:\n{json.dumps(context, indent=2)}"
        )
        parsed, err = self._invoke_json_prompt(prompt)
        if err or not parsed:
            return AICapacityAdvisorResponse(status="unavailable", model_name=self.model, error_message=err)
        return AICapacityAdvisorResponse(
            status="completed",
            model_name=self.model,
            summary=str(parsed.get("summary", "")),
            rightsizing_recommendations=[str(x) for x in parsed.get("rightsizing_recommendations", [])],
            estimated_monthly_savings_note=parsed.get("estimated_monthly_savings_note"),
            limitations=parsed.get("limitations"),
        )

    def advise_alert_tuning(
        self,
        db: Session,
        project: Project,
    ) -> AIAlertTuningResponse:
        rules = db.query(AlertRule).filter((AlertRule.project_id == project.id) | (AlertRule.project_id.is_(None))).all()
        alerts = (
            db.query(Alert)
            .filter(Alert.project_id == project.id)
            .order_by(Alert.triggered_at.desc())
            .limit(30)
            .all()
        )
        context = {
            "project": project.name,
            "rules": [
                {
                    "name": r.name,
                    "metric_type": r.metric_type,
                    "operator": r.operator,
                    "threshold": r.threshold,
                    "severity": r.severity,
                    "enabled": r.enabled,
                }
                for r in rules
            ],
            "recent_alerts": [
                {"title": a.title, "severity": a.severity, "status": a.status}
                for a in alerts
            ],
        }
        prompt = (
            "Analyze alert rules and firing history below to reduce alert noise and flapping. "
            "Respond strictly in JSON:\n"
            '{"summary": "...", "noisy_rules": ["..."], "tuning_recommendations": ["..."]}\n\n'
            f"CONTEXT:\n{json.dumps(context, indent=2)}"
        )
        parsed, err = self._invoke_json_prompt(prompt)
        if err or not parsed:
            return AIAlertTuningResponse(status="unavailable", model_name=self.model, error_message=err)
        return AIAlertTuningResponse(
            status="completed",
            model_name=self.model,
            summary=str(parsed.get("summary", "")),
            noisy_rules=[str(x) for x in parsed.get("noisy_rules", [])],
            tuning_recommendations=[str(x) for x in parsed.get("tuning_recommendations", [])],
        )

    def generate_reliability_brief(
        self,
        db: Session,
        project: Project,
        window_hours: int = 168,
    ) -> AIReliabilityBriefResponse:
        end_dt = datetime.now(timezone.utc)
        start_dt = end_dt - timedelta(hours=window_hours)
        rel = compute_reliability_report(
            db=db, window_start=start_dt, window_end=end_dt, owner_id=project.owner_id
        )
        context = {
            "project": project.name,
            "reliability_metrics": rel.model_dump(mode="json"),
        }
        prompt = (
            "Generate an executive SRE reliability briefing from ONLY the verified metrics below. "
            "Respond strictly in JSON:\n"
            '{"headline": "...", "slo_status": "...", "key_wins": ["..."], "top_risks": ["..."], "priorities": ["..."]}\n\n'
            f"CONTEXT:\n{json.dumps(context, indent=2)}"
        )
        parsed, err = self._invoke_json_prompt(prompt)
        if err or not parsed:
            return AIReliabilityBriefResponse(status="unavailable", model_name=self.model, error_message=err)
        return AIReliabilityBriefResponse(
            status="completed",
            model_name=self.model,
            headline=str(parsed.get("headline", "")),
            slo_status=str(parsed.get("slo_status", "")),
            key_wins=[str(x) for x in parsed.get("key_wins", [])],
            top_risks=[str(x) for x in parsed.get("top_risks", [])],
            priorities=[str(x) for x in parsed.get("priorities", [])],
        )
