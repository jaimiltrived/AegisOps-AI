import json
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.models.monitoring import Alert, AlertRule

DEFAULT_ALERT_RULES = [
    {
        "name": "High CPU Utilization (> 90%)",
        "metric_type": "cpu_percent",
        "operator": "gt",
        "threshold": 90.0,
        "severity": "Critical",
    },
    {
        "name": "High Memory Utilization (> 85%)",
        "metric_type": "memory_percent",
        "operator": "gt",
        "threshold": 85.0,
        "severity": "High",
    },
    {
        "name": "Application Unavailable",
        "metric_type": "app_unavailable",
        "operator": "eq",
        "threshold": 1.0,
        "severity": "Critical",
    },
    {
        "name": "HTTP Error Rate (> 5%)",
        "metric_type": "http_error_rate",
        "operator": "gt",
        "threshold": 5.0,
        "severity": "High",
    },
    {
        "name": "Container Repeatedly Restarting (> 3 restarts)",
        "metric_type": "container_restarts",
        "operator": "gt",
        "threshold": 3.0,
        "severity": "High",
    },
]


def ensure_default_alert_rules(db: Session) -> None:
    """Seed baseline global alert rules if none exist yet."""
    existing_count = db.query(AlertRule).count()
    if existing_count > 0:
        return
    for rule_def in DEFAULT_ALERT_RULES:
        db.add(AlertRule(**rule_def))
    db.commit()


def _matches_condition(value: float, operator: str, threshold: float) -> bool:
    if operator == "gt":
        return value > threshold
    if operator == "lt":
        return value < threshold
    if operator == "eq":
        return value == threshold
    return False


def evaluate_metric_against_rules(
    db: Session,
    metric_type: str,
    value: float,
    source: str,
    target_name: str,
    project_id: Optional[str] = None,
    application_id: Optional[str] = None,
) -> list[Alert]:
    """Evaluate a measured metric against enabled AlertRules and create/resolve Alerts."""
    ensure_default_alert_rules(db)

    rules = (
        db.query(AlertRule)
        .filter(AlertRule.metric_type == metric_type, AlertRule.enabled.is_(True))
        .all()
    )

    triggered_alerts: list[Alert] = []
    for rule in rules:
        if rule.project_id is not None and rule.project_id != project_id:
            continue

        breached = _matches_condition(value, rule.operator, rule.threshold)
        existing_firing = (
            db.query(Alert)
            .filter(
                Alert.rule_id == rule.id,
                Alert.application_id == application_id,
                Alert.status == "firing",
            )
            .first()
        )

        if breached:
            if not existing_firing:
                evidence = json.dumps(
                    {
                        "target": target_name,
                        "metric_type": metric_type,
                        "observed_value": value,
                        "operator": rule.operator,
                        "threshold": rule.threshold,
                    }
                )
                alert = Alert(
                    rule_id=rule.id,
                    project_id=project_id,
                    application_id=application_id,
                    title=f"{rule.name} on {target_name}",
                    severity=rule.severity,
                    status="firing",
                    source=source,
                    evidence=evidence,
                )
                db.add(alert)
                triggered_alerts.append(alert)
        elif existing_firing:
            existing_firing.status = "resolved"
            existing_firing.resolved_at = datetime.now(timezone.utc)

    db.commit()
    return triggered_alerts
