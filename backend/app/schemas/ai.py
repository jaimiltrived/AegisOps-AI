from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class AIHypothesis(BaseModel):
    cause: str
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_cited: List[str] = []
    reasoning: str


class AIRecommendedAction(BaseModel):
    action: str
    risk_level: str = Field(pattern=r"^(Low|Medium|High)$")
    rationale: str


class AIAnalysisOutputSchema(BaseModel):
    """Strict structured JSON schema expected from the LLM."""

    summary: str
    hypotheses: List[AIHypothesis] = []
    uncertainty_notes: str
    recommended_actions: List[AIRecommendedAction] = []


class AnalyzeIncidentRequest(BaseModel):
    incident_id: str


class AIAnalysisResponse(BaseModel):
    id: str
    incident_id: str
    provider: str
    model_name: str
    status: str
    summary: Optional[str] = None
    hypotheses: List[AIHypothesis] = []
    uncertainty_notes: Optional[str] = None
    recommended_actions: List[AIRecommendedAction] = []
    error_message: Optional[str] = None
    created_at: datetime


class AICopilotRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    project_id: Optional[str] = None
    incident_id: Optional[str] = None


class AICopilotResponse(BaseModel):
    status: str
    model_name: str
    answer: Optional[str] = None
    cited_records: List[str] = []
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    limitations: Optional[str] = None
    error_message: Optional[str] = None


class AIPostmortemRequest(BaseModel):
    incident_id: str


class AIPostmortemResponse(BaseModel):
    status: str
    model_name: str
    incident_id: str
    title: Optional[str] = None
    executive_summary: Optional[str] = None
    root_cause: Optional[str] = None
    timeline_summary: List[str] = []
    recovery_actions_taken: List[str] = []
    action_items: List[str] = []
    markdown_report: Optional[str] = None
    error_message: Optional[str] = None


class AILogSummaryRequest(BaseModel):
    project_id: str
    incident_id: Optional[str] = None
    query: Optional[str] = None
    limit: int = Field(default=25, ge=1, le=100)


class AILogSummaryResponse(BaseModel):
    status: str
    model_name: str
    total_entries_analyzed: int = 0
    summary: Optional[str] = None
    anomalies: List[str] = []
    affected_components: List[str] = []
    recommended_checks: List[str] = []
    error_message: Optional[str] = None


class AISecurityTriageRequest(BaseModel):
    project_id: str
    scan_id: Optional[str] = None


class AISecurityPriorityItem(BaseModel):
    vulnerability_id: str
    package_name: str
    severity: str
    recommendation: str


class AISecurityTriageResponse(BaseModel):
    status: str
    model_name: str
    scan_id: Optional[str] = None
    risk_summary: Optional[str] = None
    priority_items: List[AISecurityPriorityItem] = []
    limitations: Optional[str] = None
    error_message: Optional[str] = None


class AIRunbookRequest(BaseModel):
    project_id: str
    incident_id: Optional[str] = None
    scenario: Optional[str] = Field(default=None, max_length=500)


class AIRunbookResponse(BaseModel):
    status: str
    model_name: str
    title: Optional[str] = None
    prechecks: List[str] = []
    steps: List[str] = []
    verification_checks: List[str] = []
    rollback_steps: List[str] = []
    safety_warnings: Optional[str] = None
    error_message: Optional[str] = None


class AIDeploymentRiskRequest(BaseModel):
    project_id: str
    deployment_id: Optional[str] = None


class AIDeploymentRiskResponse(BaseModel):
    status: str
    model_name: str
    risk_score: Optional[int] = Field(default=None, ge=0, le=100)
    risk_level: Optional[str] = None
    summary: Optional[str] = None
    risk_factors: List[str] = []
    pre_deploy_checks: List[str] = []
    rollback_readiness: Optional[str] = None
    error_message: Optional[str] = None


class AICapacityAdvisorRequest(BaseModel):
    project_id: str
    window_hours: int = Field(default=24, ge=1, le=720)


class AICapacityAdvisorResponse(BaseModel):
    status: str
    model_name: str
    summary: Optional[str] = None
    rightsizing_recommendations: List[str] = []
    estimated_monthly_savings_note: Optional[str] = None
    limitations: Optional[str] = None
    error_message: Optional[str] = None


class AIAlertTuningRequest(BaseModel):
    project_id: str


class AIAlertTuningResponse(BaseModel):
    status: str
    model_name: str
    summary: Optional[str] = None
    noisy_rules: List[str] = []
    tuning_recommendations: List[str] = []
    error_message: Optional[str] = None


class AIReliabilityBriefRequest(BaseModel):
    project_id: str
    window_hours: int = Field(default=168, ge=1, le=720)


class AIReliabilityBriefResponse(BaseModel):
    status: str
    model_name: str
    headline: Optional[str] = None
    slo_status: Optional[str] = None
    key_wins: List[str] = []
    top_risks: List[str] = []
    priorities: List[str] = []
    error_message: Optional[str] = None
