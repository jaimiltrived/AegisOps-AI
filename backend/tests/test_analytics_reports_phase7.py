from datetime import datetime, timedelta, timezone

from app.models.cicd_security import Deployment
from app.models.incident import Incident
from app.models.monitoring import Alert, MetricSnapshot
from app.models.recovery import RecoveryExecution, RecoveryRequest


def _auth_headers(client, email="p7@aegisops.dev", username="p7_user"):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": "Phase7 SRE",
            "password": "StrongPassword123!",
        },
    )
    return {"Authorization": f"Bearer {res.json()['access_token']}"}, res.json()["user"]["id"]


def test_empty_db_missing_telemetry_and_invalid_date_range(client):
    headers, _ = _auth_headers(client, "empty7@aegisops.dev", "empty7")

    # Empty DB -> telemetry_available=False, averages are None (not 0)
    res = client.get("/api/v1/analytics/resources", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert data["telemetry_available"] is False
    assert data["cpu_avg_percent"] is None
    assert data["memory_avg_percent"] is None

    # Cost estimate with missing telemetry -> disclaimer present, totals None
    cost_res = client.get("/api/v1/analytics/costs", headers=headers)
    assert cost_res.status_code == 200
    assert cost_res.json()["is_estimate"] is True
    assert cost_res.json()["estimated_total_monthly_usd"] is None

    # Empty reliability report -> rates/MTTD/MTTR are None
    rel_res = client.get("/api/v1/reports/reliability", headers=headers)
    assert rel_res.status_code == 200
    assert rel_res.json()["mttd_seconds"] is None
    assert rel_res.json()["deployment_success_rate_percent"] is None

    # Invalid date range (start >= end) -> 400
    bad_range = client.get(
        "/api/v1/reports/reliability",
        params={
            "start_date": "2026-12-26T12:00:00Z",
            "end_date": "2026-12-25T12:00:00Z",
        },
        headers=headers,
    )
    assert bad_range.status_code == 400


def test_zero_value_metrics_distinguished_from_missing_and_cost_calculated(client, db_session):
    owner_headers, _ = _auth_headers(client, "zero7@aegisops.dev", "zero7")
    other_headers, _ = _auth_headers(client, "other7@aegisops.dev", "other7")

    proj = client.post("/api/v1/projects", json={"name": "ZeroProj"}, headers=owner_headers).json()
    app_obj = client.post(
        "/api/v1/applications",
        json={"project_id": proj["id"], "name": "idle-worker", "environment": "staging"},
        headers=owner_headers,
    ).json()

    # Non-owner cannot query project analytics
    assert (
        client.get(
            "/api/v1/analytics/resources",
            params={"project_id": proj["id"]},
            headers=other_headers,
        ).status_code
        == 403
    )

    # Record explicit 0.0% CPU & 10.0% Memory
    db_session.add_all(
        [
            MetricSnapshot(
                application_id=app_obj["id"],
                source="prometheus",
                target_name="idle-worker",
                metric_name="cpu_percent",
                metric_value=0.0,
                unit="%",
            ),
            MetricSnapshot(
                application_id=app_obj["id"],
                source="prometheus",
                target_name="idle-worker",
                metric_name="memory_percent",
                metric_value=10.0,
                unit="%",
            ),
        ]
    )
    db_session.commit()

    res = client.get(
        "/api/v1/analytics/resources",
        params={"project_id": proj["id"]},
        headers=owner_headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["telemetry_available"] is True
    assert data["cpu_avg_percent"] == 0.0
    assert data["memory_avg_percent"] == 10.0
    assert data["storage_avg_percent"] is None  # Still missing
    assert data["targets"][0]["classification"] == "idle"

    cost_res = client.get(
        "/api/v1/analytics/costs",
        params={"project_id": proj["id"]},
        headers=owner_headers,
    ).json()
    assert cost_res["is_estimate"] is True
    assert cost_res["estimated_total_monthly_usd"] > 0
    assert cost_res["potential_monthly_savings_usd"] > 0


def test_reliability_formulas_mttd_mttr_and_rates(client, db_session):
    headers, user_id = _auth_headers(client, "rel7@aegisops.dev", "rel7")
    proj = client.post("/api/v1/projects", json={"name": "RelProj"}, headers=headers).json()

    now = datetime.now(timezone.utc)
    alert = Alert(
        project_id=proj["id"],
        title="High CPU",
        severity="Critical",
        status="resolved",
        source="prometheus",
        triggered_at=now - timedelta(seconds=120),
    )
    db_session.add(alert)
    db_session.flush()

    inc = Incident(
        project_id=proj["id"],
        alert_id=alert.id,
        title="CPU Incident",
        severity="Critical",
        status="Resolved",
        detection_source="alert_engine",
        first_detected_at=now - timedelta(seconds=90),
        resolved_at=now - timedelta(seconds=30),
    )
    db_session.add(inc)

    db_session.add_all(
        [
            Deployment(
                project_id=proj["id"],
                repository="jaimiltrived/AegisOps-AI",
                commit_sha="1111111",
                image_tag="v1",
                build_status="success",
                deployment_status="verified",
                health_verified=True,
            ),
            Deployment(
                project_id=proj["id"],
                repository="jaimiltrived/AegisOps-AI",
                commit_sha="2222222",
                image_tag="v2",
                build_status="failed",
                deployment_status="failed",
                health_verified=False,
            ),
        ]
    )

    rec_req = RecoveryRequest(
        project_id=proj["id"],
        action_type="run_health_check",
        target_resource="api",
        requested_by_id=user_id,
        requires_approval=False,
        dry_run=False,
        approval_status="auto_approved",
        execution_status="succeeded",
    )
    db_session.add(rec_req)
    db_session.flush()
    db_session.add(
        RecoveryExecution(
            request_id=rec_req.id,
            status="succeeded",
            output="Healthy",
            verification_status="healthy",
            started_at=now - timedelta(seconds=20),
            completed_at=now - timedelta(seconds=10),
        )
    )
    db_session.commit()

    ov = client.get("/api/v1/reports/overview", headers=headers)
    assert ov.status_code == 200
    rel = ov.json()["reliability"]
    assert rel["mttd_seconds"] == 30.0
    assert rel["mttr_seconds"] == 60.0
    assert rel["deployment_success_rate_percent"] == 50.0
    assert rel["recovery_success_rate_percent"] == 100.0
    assert rel["recovery_effectiveness_percent"] == 100.0
    assert len(rel["formulas"]) >= 4
