from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.api.v1.projects import _get_authorized_project
from app.core.database import get_db
from app.models.cicd_security import SecurityScan, Vulnerability
from app.models.monitoring import Project
from app.models.user import User, UserRole
from app.schemas.cicd_security import (
    SecurityScanCreateRequest,
    SecurityScanResponse,
    VulnerabilityResponse,
)
from app.services.notifications import notify_project_owner
from app.services.trivy_scanner import TrivyScannerService

router = APIRouter(prefix="/security", tags=["DevSecOps Security"])


def get_trivy_scanner() -> TrivyScannerService:
    return TrivyScannerService()


@router.post("/scans", response_model=SecurityScanResponse, status_code=status.HTTP_201_CREATED)
def run_security_scan(
    payload: SecurityScanCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    scanner: TrivyScannerService = Depends(get_trivy_scanner),
):
    """Run a Trivy security scan against an authorized project target."""
    _get_authorized_project(payload.project_id, current_user, db, require_write=True)
    try:
        scan = scanner.run_scan(
            db=db,
            project_id=payload.project_id,
            target=payload.target,
            scan_type=payload.scan_type,
            application_id=payload.application_id,
        )
        notify_project_owner(
            db=db,
            project_id=payload.project_id,
            category="security",
            severity="Critical" if scan.critical_count > 0 else "Info",
            title=f"Security Scan {scan.status.title()}: {scan.target}",
            message=f"Critical: {scan.critical_count}, High: {scan.high_count}, Medium: {scan.medium_count}",
            resource_type="security_scan",
            resource_id=scan.id,
        )
        db.commit()
        return scan
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/scans", response_model=List[SecurityScanResponse])
def list_security_scans(
    project_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(SecurityScan).join(Project, SecurityScan.project_id == Project.id)
    if current_user.role != UserRole.ADMINISTRATOR:
        query = query.filter(Project.owner_id == current_user.id)
    if project_id:
        query = query.filter(SecurityScan.project_id == project_id)
    return query.order_by(SecurityScan.scanned_at.desc()).all()


@router.get("/vulnerabilities", response_model=List[VulnerabilityResponse])
def list_vulnerabilities(
    severity: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Vulnerability)
        .join(SecurityScan, Vulnerability.scan_id == SecurityScan.id)
        .join(Project, SecurityScan.project_id == Project.id)
    )
    if current_user.role != UserRole.ADMINISTRATOR:
        query = query.filter(Project.owner_id == current_user.id)
    if severity:
        query = query.filter(Vulnerability.severity == severity.upper())
    return query.limit(200).all()
