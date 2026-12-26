from app.api.v1.incidents import get_loki_service
from app.main import app
from app.models.monitoring import MetricSnapshot
from app.schemas.incidents import LokiLogEntry, LokiQueryResponse
from app.services.loki_client import LokiService


def _auth_headers(client, email="inc_owner@aegisops.dev", username="inc_owner"):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": "Incident Owner",
            "password": "StrongPassword123!",
        },
    )
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_incident_lifecycle_timeline_and_authorization(client):
    owner_headers = _auth_headers(client, "inc1@aegisops.dev", "inc1")
    other_headers = _auth_headers(client, "inc2@aegisops.dev", "inc2")

    proj = client.post("/api/v1/projects", json={"name": "Checkout"}, headers=owner_headers).json()

    create_res = client.post(
        "/api/v1/incidents",
        json={
            "project_id": proj["id"],
            "title": "Payment API HTTP 500 spike",
            "description": "Error rate above 5%",
            "severity": "Critical",
        },
        headers=owner_headers,
    )
    assert create_res.status_code == 201
    inc = create_res.json()
    assert inc["status"] == "Detected"
    assert len(inc["events"]) == 1

    # Non-owner blocked
    assert client.get(f"/api/v1/incidents/{inc['id']}", headers=other_headers).status_code == 403

    # Transition to Resolved sets resolved_at and adds timeline event
    upd_res = client.patch(
        f"/api/v1/incidents/{inc['id']}/status",
        json={"status": "Resolved", "note": "Config reverted"},
        headers=owner_headers,
    )
    assert upd_res.status_code == 200
    resolved = upd_res.json()
    assert resolved["status"] == "Resolved"
    assert resolved["resolved_at"] is not None
    assert len(resolved["events"]) == 2


def test_investigate_correlates_metrics_and_loki_logs(client, db_session):
    headers = _auth_headers(client, "loki_user@aegisops.dev", "loki_user")
    proj = client.post("/api/v1/projects", json={"name": "Core"}, headers=headers).json()
    app_obj = client.post(
        "/api/v1/applications",
        json={"project_id": proj["id"], "name": "billing-api", "environment": "production"},
        headers=headers,
    ).json()

    db_session.add(
        MetricSnapshot(
            application_id=app_obj["id"],
            source="health_check",
            target_name="billing-api",
            metric_name="http_response_time_ms",
            metric_value=1250.5,
            unit="ms",
        )
    )
    db_session.commit()

    inc = client.post(
        "/api/v1/incidents",
        json={
            "project_id": proj["id"],
            "application_id": app_obj["id"],
            "title": "Latency spike on billing-api",
            "severity": "High",
        },
        headers=headers,
    ).json()

    class MockLokiService:
        def query_logs(self, logql: str, limit: int = 50, lookback_minutes: int = 60):
            return LokiQueryResponse(
                available=True,
                loki_url="http://localhost:3100",
                query=logql,
                entries=[
                    LokiLogEntry(
                        timestamp="2026-12-26T12:00:00+00:00",
                        line="ERROR: database connection timeout",
                        labels={"app": "billing-api"},
                    )
                ],
            )

    app.dependency_overrides[get_loki_service] = lambda: MockLokiService()
    try:
        inv_res = client.post(f"/api/v1/incidents/{inc['id']}/investigate", headers=headers)
        assert inv_res.status_code == 200
        data = inv_res.json()
        assert data["status"] == "Investigating"
        assert len(data["evidence"]) == 2
        sources = {e["source"] for e in data["evidence"]}
        assert sources == {"metric_snapshots", "loki"}
    finally:
        app.dependency_overrides.pop(get_loki_service, None)


def test_loki_unavailable_handled_gracefully(client):
    headers = _auth_headers(client, "loki_down@aegisops.dev", "loki_down")
    app.dependency_overrides[get_loki_service] = lambda: LokiService(
        base_url="http://127.0.0.1:59998", timeout=0.2
    )
    try:
        res = client.get("/api/v1/incidents/logs/query", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["available"] is False
        assert data["entries"] == []
        assert "Loki unavailable" in data["error"]
    finally:
        app.dependency_overrides.pop(get_loki_service, None)
