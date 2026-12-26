from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class LokiLogEntry(BaseModel):
    timestamp: str
    line: str
    labels: Dict[str, str] = {}


class LokiQueryResponse(BaseModel):
    available: bool
    loki_url: str
    query: str
    error: Optional[str] = None
    entries: List[LokiLogEntry] = []


class IncidentCreateRequest(BaseModel):
    project_id: str
    application_id: Optional[str] = None
    alert_id: Optional[str] = None
    title: str = Field(min_length=3, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    severity: str = Field(default="High", pattern=r"^(Critical|High|Medium|Low)$")
    detection_source: str = Field(default="manual", max_length=50)


class IncidentStatusUpdateRequest(BaseModel):
    status: str = Field(
        pattern=r"^(Detected|Investigating|Identified|Awaiting Approval|Recovering|Resolved|Failed|Closed)$"
    )
    note: Optional[str] = Field(default=None, max_length=1000)


class IncidentNoteRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class IncidentEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    actor_id: Optional[str]
    event_type: str
    message: str
    metadata_json: Optional[str]
    created_at: datetime


class IncidentEvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    incident_id: str
    evidence_type: str
    source: str
    summary: str
    payload_json: str
    collected_at: datetime


class IncidentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    application_id: Optional[str]
    alert_id: Optional[str]
    title: str
    description: Optional[str]
    severity: str
    status: str
    detection_source: str
    root_cause_hypothesis: Optional[str]
    recovery_recommendation: Optional[str]
    first_detected_at: datetime
    last_updated_at: datetime
    resolved_at: Optional[datetime]


class IncidentDetailResponse(IncidentResponse):
    events: List[IncidentEventResponse] = []
    evidence: List[IncidentEvidenceResponse] = []
