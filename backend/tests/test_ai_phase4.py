import json
from unittest.mock import AsyncMock, MagicMock, patch

import httpx

from app.api.v1.ai import get_ai_analyzer
from app.main import app
from app.services.ai_analyzer import OllamaAnalyzerService


def _auth_headers(client, email="ai_owner@aegisops.dev", username="ai_owner"):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": "AI SRE",
            "password": "StrongPassword123!",
        },
    )
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_critical_alert_auto_creates_incident_and_rejects_invalid_transition(client):
    headers = _auth_headers(client, "auto_inc@aegisops.dev", "auto_inc")
    proj = client.post("/api/v1/projects", json={"name": "AutoProj"}, headers=headers).json()
    app_obj = client.post(
        "/api/v1/applications",
        json={
            "project_id": proj["id"],
            "name": "orders-api",
            "environment": "production",
            "health_check_url": "http://localhost:9999/health",
        },
        headers=headers,
    ).json()

    with patch("app.services.health_checker.httpx.AsyncClient") as mock_client_cls:
        mock_instance = AsyncMock()
        mock_instance.get.side_effect = httpx.TimeoutException("Timed out")
        mock_client_cls.return_value.__aenter__.return_value = mock_instance
        client.post(f"/api/v1/applications/{app_obj['id']}/check", headers=headers)

    incidents = client.get("/api/v1/incidents", headers=headers).json()
    assert len(incidents) == 1
    inc_id = incidents[0]["id"]
    assert incidents[0]["detection_source"] == "alert_engine"

    # Close the incident, then verify invalid transition back to Detected is rejected with 400
    assert (
        client.patch(
            f"/api/v1/incidents/{inc_id}/status",
            json={"status": "Closed"},
            headers=headers,
        ).status_code
        == 200
    )
    invalid_res = client.patch(
        f"/api/v1/incidents/{inc_id}/status",
        json={"status": "Detected"},
        headers=headers,
    )
    assert invalid_res.status_code == 400


def test_ai_analyze_incident_structured_output_success(client):
    headers = _auth_headers(client, "ai_ok@aegisops.dev", "ai_ok")
    proj = client.post("/api/v1/projects", json={"name": "AIProj"}, headers=headers).json()
    inc = client.post(
        "/api/v1/incidents",
        json={"project_id": proj["id"], "title": "DB Connection Pool Exhausted", "severity": "Critical"},
        headers=headers,
    ).json()

    valid_llm_payload = {
        "summary": "Database connection pool errors observed on service startup.",
        "hypotheses": [
            {
                "cause": "Max database connections exceeded after deployment",
                "confidence": 0.82,
                "evidence_cited": ["DB Connection Pool Exhausted"],
                "reasoning": "Consistent with connection timeout errors.",
            }
        ],
        "uncertainty_notes": "No Prometheus metrics attached yet; verify pg_stat_activity.",
        "recommended_actions": [
            {
                "action": "Inspect database pool size configuration",
                "risk_level": "Low",
                "rationale": "Read-only inspection before restarting containers.",
            }
        ],
    }

    mock_http_res = MagicMock()
    mock_http_res.raise_for_status.return_value = None
    mock_http_res.json.return_value = {"response": json.dumps(valid_llm_payload)}

    with patch("app.services.ai_analyzer.httpx.Client") as mock_client_cls:
        mock_client_cls.return_value.__enter__.return_value.post.return_value = mock_http_res
        res = client.post(
            "/api/v1/ai/analyze-incident",
            json={"incident_id": inc["id"]},
            headers=headers,
        )

    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "completed"
    assert len(data["hypotheses"]) == 1
    assert data["hypotheses"][0]["confidence"] == 0.82
    assert "pg_stat_activity" in data["uncertainty_notes"]

    # Verify incident updated with hypothesis and timeline event
    updated_inc = client.get(f"/api/v1/incidents/{inc['id']}", headers=headers).json()
    assert "Max database connections exceeded" in updated_inc["root_cause_hypothesis"]
    assert any(e["event_type"] == "ai_analysis_completed" for e in updated_inc["events"])


def test_ai_ollama_unavailable_and_invalid_output_handling(client):
    headers = _auth_headers(client, "ai_err@aegisops.dev", "ai_err")
    proj = client.post("/api/v1/projects", json={"name": "AIErrProj"}, headers=headers).json()
    inc = client.post(
        "/api/v1/incidents",
        json={"project_id": proj["id"], "title": "Unknown 502", "severity": "High"},
        headers=headers,
    ).json()

    # 1. Ollama unreachable -> status="unavailable"
    app.dependency_overrides[get_ai_analyzer] = lambda: OllamaAnalyzerService(
        base_url="http://127.0.0.1:59997", timeout=0.2
    )
    try:
        unavail_res = client.post(
            "/api/v1/ai/analyze-incident",
            json={"incident_id": inc["id"]},
            headers=headers,
        )
        assert unavail_res.status_code == 200
        assert unavail_res.json()["status"] == "unavailable"
        assert "Ollama unavailable" in unavail_res.json()["error_message"]
    finally:
        app.dependency_overrides.pop(get_ai_analyzer, None)

    # 2. Invalid JSON from LLM -> status="invalid_output"
    bad_http_res = MagicMock()
    bad_http_res.raise_for_status.return_value = None
    bad_http_res.json.return_value = {"response": "not valid json {{{"}

    with patch("app.services.ai_analyzer.httpx.Client") as mock_client_cls:
        mock_client_cls.return_value.__enter__.return_value.post.return_value = bad_http_res
        invalid_res = client.post(
            "/api/v1/ai/analyze-incident",
            json={"incident_id": inc["id"]},
            headers=headers,
        )
    assert invalid_res.status_code == 200
    assert invalid_res.json()["status"] == "invalid_output"
