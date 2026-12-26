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
