from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.v1.incidents import _get_authorized_incident
from app.api.v1.projects import _get_authorized_project
from app.core.database import get_db
from app.models.ai_analysis import AIAnalysis
from app.models.incident import Incident
from app.models.user import User
from app.schemas.ai import (
    AIAlertTuningRequest,
    AIAlertTuningResponse,
    AIAnalysisResponse,
    AICapacityAdvisorRequest,
    AICapacityAdvisorResponse,
    AICopilotRequest,
    AICopilotResponse,
    AIDeploymentRiskRequest,
    AIDeploymentRiskResponse,
    AILogSummaryRequest,
    AILogSummaryResponse,
    AIPostmortemRequest,
    AIPostmortemResponse,
    AIReliabilityBriefRequest,
    AIReliabilityBriefResponse,
    AIRunbookRequest,
    AIRunbookResponse,
    AISecurityTriageRequest,
    AISecurityTriageResponse,
    AnalyzeIncidentRequest,
)
from app.services.ai_analyzer import OllamaAnalyzerService, _to_response
from app.services.ai_sre_tools import AISREToolsService

router = APIRouter(prefix="/ai", tags=["AI Root Cause Analysis"])


def get_ai_analyzer() -> OllamaAnalyzerService:
    return OllamaAnalyzerService()


def get_ai_sre_tools() -> AISREToolsService:
    return AISREToolsService()


@router.post("/analyze-incident", response_model=AIAnalysisResponse)
def analyze_incident(
    payload: AnalyzeIncidentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    analyzer: OllamaAnalyzerService = Depends(get_ai_analyzer),
):
    """Run evidence-grounded AI Root Cause Analysis for an authorized incident."""
    incident = _get_authorized_incident(payload.incident_id, current_user, db, require_write=True)
    return analyzer.analyze_incident(db=db, incident=incident, actor_id=current_user.id)


@router.get("/analyses/{analysis_id}", response_model=AIAnalysisResponse)
def get_analysis(
    analysis_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = db.query(AIAnalysis).filter(AIAnalysis.id == analysis_id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="AI analysis not found")
    incident = db.query(Incident).filter(Incident.id == record.incident_id).first()
    if incident:
        _get_authorized_project(incident.project_id, current_user, db)
    return _to_response(record)


@router.get("/incidents/{incident_id}/analyses", response_model=List[AIAnalysisResponse])
def list_incident_analyses(
    incident_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_authorized_incident(incident_id, current_user, db)
    records = (
        db.query(AIAnalysis)
        .filter(AIAnalysis.incident_id == incident_id)
        .order_by(AIAnalysis.created_at.desc())
        .all()
    )
    return [_to_response(r) for r in records]


@router.post("/copilot", response_model=AICopilotResponse)
def ai_copilot_qa(
    payload: AICopilotRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    tools: AISREToolsService = Depends(get_ai_sre_tools),
):
    """Answer an SRE question grounded strictly in authorized project/incident evidence."""
    incident = None
    project = None
    if payload.incident_id:
        incident = _get_authorized_incident(payload.incident_id, current_user, db)
    elif payload.project_id:
        project = _get_authorized_project(payload.project_id, current_user, db)
    return tools.copilot_qa(db=db, question=payload.question, project=project, incident=incident)


@router.post("/postmortem", response_model=AIPostmortemResponse)
def ai_generate_postmortem(
    payload: AIPostmortemRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    tools: AISREToolsService = Depends(get_ai_sre_tools),
):
    """Generate a structured Markdown postmortem for an authorized incident."""
    incident = _get_authorized_incident(payload.incident_id, current_user, db)
    return tools.generate_postmortem(db=db, incident=incident)


@router.post("/log-summary", response_model=AILogSummaryResponse)
def ai_summarize_logs(
    payload: AILogSummaryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    tools: AISREToolsService = Depends(get_ai_sre_tools),
):
    """Summarize log anomalies and error patterns from incident evidence or Loki."""
    project = _get_authorized_project(payload.project_id, current_user, db)
    incident = (
        _get_authorized_incident(payload.incident_id, current_user, db)
        if payload.incident_id
        else None
    )
    return tools.summarize_logs(
        db=db, project=project, incident=incident, query=payload.query, limit=payload.limit
    )


@router.post("/security-triage", response_model=AISecurityTriageResponse)
def ai_triage_security(
    payload: AISecurityTriageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    tools: AISREToolsService = Depends(get_ai_sre_tools),
):
    """Prioritize Trivy CVEs and recommend remediation for an authorized project scan."""
    project = _get_authorized_project(payload.project_id, current_user, db)
    return tools.triage_security(db=db, project=project, scan_id=payload.scan_id)


@router.post("/runbook", response_model=AIRunbookResponse)
def ai_generate_runbook(
    payload: AIRunbookRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    tools: AISREToolsService = Depends(get_ai_sre_tools),
):
    """Generate a step-by-step advisory SRE runbook for an incident or scenario."""
    project = _get_authorized_project(payload.project_id, current_user, db)
    incident = (
        _get_authorized_incident(payload.incident_id, current_user, db)
        if payload.incident_id
        else None
    )
    return tools.generate_runbook(
        db=db, project=project, incident=incident, scenario=payload.scenario
    )


@router.post("/deployment-risk", response_model=AIDeploymentRiskResponse)
def ai_deployment_risk(
    payload: AIDeploymentRiskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    tools: AISREToolsService = Depends(get_ai_sre_tools),
):
    """Evaluate deployment risk from verified deployment and incident history."""
    project = _get_authorized_project(payload.project_id, current_user, db)
    return tools.analyze_deployment_risk(
        db=db, project=project, deployment_id=payload.deployment_id
    )


@router.post("/capacity-advisor", response_model=AICapacityAdvisorResponse)
def ai_capacity_advisor(
    payload: AICapacityAdvisorRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    tools: AISREToolsService = Depends(get_ai_sre_tools),
):
    """Recommend rightsizing and cost optimizations from recorded metrics and local estimates."""
    project = _get_authorized_project(payload.project_id, current_user, db)
    return tools.advise_capacity_and_cost(
        db=db, project=project, window_hours=payload.window_hours
    )


@router.post("/alert-tuning", response_model=AIAlertTuningResponse)
def ai_alert_tuning(
    payload: AIAlertTuningRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    tools: AISREToolsService = Depends(get_ai_sre_tools),
):
    """Identify noisy alert rules and recommend threshold/cooldown tuning."""
    project = _get_authorized_project(payload.project_id, current_user, db)
    return tools.advise_alert_tuning(db=db, project=project)


@router.post("/reliability-brief", response_model=AIReliabilityBriefResponse)
def ai_reliability_brief(
    payload: AIReliabilityBriefRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    tools: AISREToolsService = Depends(get_ai_sre_tools),
):
    """Generate an executive SRE reliability briefing from MTTD/MTTR and recovery rates."""
    project = _get_authorized_project(payload.project_id, current_user, db)
    return tools.generate_reliability_brief(
        db=db, project=project, window_hours=payload.window_hours
    )
