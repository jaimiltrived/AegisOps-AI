from typing import Optional
from sqlalchemy.orm import Session

from app.models.monitoring import Project
from app.models.notifications_auth import Notification


def create_notification(
    db: Session,
    user_id: str,
    category: str,
    title: str,
    message: str,
    severity: str = "Info",
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
) -> Notification:
    """Create an in-app notification for a specific user."""
    notif = Notification(
        user_id=user_id,
        category=category,
        severity=severity,
        title=title,
        message=message,
        resource_type=resource_type,
        resource_id=resource_id,
    )
    db.add(notif)
    return notif


def notify_project_owner(
    db: Session,
    project_id: str,
    category: str,
    title: str,
    message: str,
    severity: str = "Info",
    resource_type: Optional[str] = None,
    resource_id: Optional[str] = None,
) -> Optional[Notification]:
    """Create an in-app notification for the owner of the given project."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        return None
    return create_notification(
        db=db,
        user_id=project.owner_id,
        category=category,
        title=title,
        message=message,
        severity=severity,
        resource_type=resource_type,
        resource_id=resource_id,
    )
