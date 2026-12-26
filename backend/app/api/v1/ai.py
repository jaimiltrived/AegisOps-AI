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
from app.schemas.ai import AIAnalysisResponse, AnalyzeIncidentRequest
from app.services.ai_analyzer import OllamaAnalyzerService, _to_response

router = APIRouter(prefix="/ai", tags=["AI Root Cause Analysis"])


def get_ai_analyzer() -> OllamaAnalyzerService:
    return OllamaAnalyzerService()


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
