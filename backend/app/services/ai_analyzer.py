import json
from typing import Any, Dict, Optional

import httpx
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.ai_analysis import AIAnalysis
from app.models.incident import Incident, IncidentEvent
from app.models.monitoring import Application, MetricSnapshot
from app.schemas.ai import AIAnalysisOutputSchema, AIAnalysisResponse


def _build_evidence_context(db: Session, incident: Incident) -> Dict[str, Any]:
    """Assemble strictly verified database facts for the LLM prompt (no invented data)."""
    app_info = None
    if incident.application_id:
        app_obj = db.query(Application).filter(Application.id == incident.application_id).first()
        if app_obj:
            app_info = {
                "name": app_obj.name,
                "environment": app_obj.environment,
                "status": app_obj.status,
                "last_http_status": app_obj.last_http_status,
                "last_response_time_ms": app_obj.last_response_time_ms,
            }

    evidence_items = [
        {
            "type": ev.evidence_type,
            "source": ev.source,
            "summary": ev.summary,
            "payload": ev.payload_json[:1500],
            "collected_at": ev.collected_at.isoformat(),
        }
        for ev in incident.evidence[:10]
    ]

    recent_metrics = []
    if incident.application_id:
        snaps = (
            db.query(MetricSnapshot)
            .filter(MetricSnapshot.application_id == incident.application_id)
            .order_by(MetricSnapshot.recorded_at.desc())
            .limit(10)
            .all()
        )
        recent_metrics = [
            {
                "metric": s.metric_name,
                "value": s.metric_value,
                "unit": s.unit,
                "recorded_at": s.recorded_at.isoformat(),
            }
            for s in snaps
        ]

    return {
        "incident": {
            "id": incident.id,
            "title": incident.title,
            "description": incident.description,
            "severity": incident.severity,
            "status": incident.status,
            "detection_source": incident.detection_source,
            "first_detected_at": incident.first_detected_at.isoformat(),
        },
        "application": app_info,
        "attached_evidence": evidence_items,
        "recent_metrics": recent_metrics,
    }


def _to_response(record: AIAnalysis) -> AIAnalysisResponse:
    return AIAnalysisResponse(
        id=record.id,
        incident_id=record.incident_id,
        provider=record.provider,
        model_name=record.model_name,
        status=record.status,
        summary=record.summary,
        hypotheses=json.loads(record.hypotheses_json or "[]"),
        uncertainty_notes=record.uncertainty_notes,
        recommended_actions=json.loads(record.recommended_actions_json or "[]"),
        error_message=record.error_message,
        created_at=record.created_at,
    )


class OllamaAnalyzerService:
    """Evidence-grounded Root Cause Analysis service using local Ollama inference."""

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

    def analyze_incident(
        self, db: Session, incident: Incident, actor_id: Optional[str] = None
    ) -> AIAnalysisResponse:
        context = _build_evidence_context(db, incident)
        context_json = json.dumps(context, indent=2)

        missing_evidence_note = ""
        if not context["attached_evidence"] and not context["recent_metrics"]:
            missing_evidence_note = (
                "NOTE: No metrics or log evidence are attached yet. "
                "Explicitly state this uncertainty and do not invent measurements."
            )

        prompt = (
            "You are an expert Site Reliability Engineer. Analyze ONLY the verified incident evidence below. "
            "Never invent logs, metrics, or deployment events. Distinguish verified facts from hypotheses. "
            f"{missing_evidence_note}\n\n"
            "Respond strictly with valid JSON matching this schema:\n"
            "{\n"
            '  "summary": "concise factual summary",\n'
            '  "hypotheses": [{"cause": "...", "confidence": 0.0-1.0, "evidence_cited": ["..."], "reasoning": "..."}],\n'
            '  "uncertainty_notes": "what is missing or uncertain and what to check next",\n'
            '  "recommended_actions": [{"action": "...", "risk_level": "Low|Medium|High", "rationale": "..."}]\n'
            "}\n\n"
            f"VERIFIED EVIDENCE:\n{context_json}"
        )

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
                raw_response = res.json().get("response", "")
        except Exception as exc:
            record = AIAnalysis(
                incident_id=incident.id,
                provider="ollama",
                model_name=self.model,
                status="unavailable",
                raw_prompt_context=context_json,
                error_message=f"Ollama unavailable: {exc}",
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return _to_response(record)

        try:
            parsed_json = json.loads(raw_response)
            validated = AIAnalysisOutputSchema.model_validate(parsed_json)
        except (json.JSONDecodeError, ValidationError) as exc:
            record = AIAnalysis(
                incident_id=incident.id,
                provider="ollama",
                model_name=self.model,
                status="invalid_output",
                raw_prompt_context=context_json,
                error_message=f"Invalid LLM structured output: {exc}",
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return _to_response(record)

        record = AIAnalysis(
            incident_id=incident.id,
            provider="ollama",
            model_name=self.model,
            status="completed",
            summary=validated.summary,
            hypotheses_json=json.dumps([h.model_dump() for h in validated.hypotheses]),
            uncertainty_notes=validated.uncertainty_notes,
            recommended_actions_json=json.dumps([a.model_dump() for a in validated.recommended_actions]),
            raw_prompt_context=context_json,
        )
        db.add(record)

        if validated.hypotheses:
            top = validated.hypotheses[0]
            incident.root_cause_hypothesis = f"{top.cause} (confidence: {int(top.confidence * 100)}%)"
        if validated.recommended_actions:
            incident.recovery_recommendation = validated.recommended_actions[0].action

        db.add(
            IncidentEvent(
                incident_id=incident.id,
                actor_id=actor_id,
                event_type="ai_analysis_completed",
                message=f"AI Root Cause Analysis completed via {self.model}",
            )
        )
        db.commit()
        db.refresh(record)
        return _to_response(record)
