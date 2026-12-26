from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class RecoveryActionCatalogItem(BaseModel):
    action_type: str
    title: str
    description: str
    impact_level: str
    requires_approval: bool


class RecoveryActionsCatalogResponse(BaseModel):
    emergency_disabled: bool
    actions: List[RecoveryActionCatalogItem]


class RecoveryCreateRequest(BaseModel):
    project_id: str
    incident_id: Optional[str] = None
    application_id: Optional[str] = None
    action_type: str
    target_resource: str = Field(min_length=1, max_length=200)
    parameters: Dict[str, Any] = {}
    dry_run: bool = False


class RecoveryExecutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    request_id: str
    status: str
    output: str
    verification_status: Optional[str]
    started_at: datetime
    completed_at: datetime


class RecoveryRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    incident_id: Optional[str]
    application_id: Optional[str]
    action_type: str
    target_resource: str
    parameters_json: str
    requested_by_id: str
    approved_by_id: Optional[str]
    requires_approval: bool
    dry_run: bool
    approval_status: str
    execution_status: str
    created_at: datetime
    approved_at: Optional[datetime]
    executed_at: Optional[datetime]
    executions: List[RecoveryExecutionResponse] = []


class EmergencyStopRequest(BaseModel):
    disabled: bool
