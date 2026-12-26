import importlib.util
import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import httpx

from app.api.v1.recovery import get_recovery_engine
from app.core.security import hash_password
from app.models.user import User, UserRole
from app.services.recovery_engine import RecoveryExecutionEngine


def _load_demo_app():
    demo_path = Path(__file__).resolve().parents[2] / "demo-app" / "app.py"
    spec = importlib.util.spec_from_file_location("demo_app_module", demo_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod.app


def test_e2e_crash_detect_investigate_approve_recover_verify(client, db_session):
    demo_app = _load_demo_app()
    demo_transport = httpx.ASGITransport(app=demo_app)

    # 1. Register developer & create admin approver
    dev_res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "e2e_dev@aegisops.dev",
            "username": "e2e_dev",
            "full_name": "E2E Developer",
            "password": "StrongPassword123!",
        },
    )
    dev_headers = {"Authorization": f"Bearer {dev_res.json()['access_token']}"}

    admin = User(
        email="e2e_admin@aegisops.dev",
        username="e2e_admin",
        full_name="E2E Admin",
        hashed_password=hash_password("AdminPassword123!"),
        role=UserRole.ADMINISTRATOR,
    )
    db_session.add(admin)
    db_session.commit()
    admin_headers = {
        "Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'email': 'e2e_admin@aegisops.dev', 'password': 'AdminPassword123!'}).json()['access_token']}"
    }

    # 2. Create project and register sample-payment-api
    proj = client.post("/api/v1/projects", json={"name": "E2E Demo Project"}, headers=dev_headers).json()
    app_obj = client.post(
        "/api/v1/applications",
        json={
            "project_id": proj["id"],
            "name": "sample-payment-api",
            "environment": "production",
            "health_check_url": "http://demo-app/health",
        },
        headers=dev_headers,
    ).json()

    real_async_client_cls = httpx.AsyncClient

    def demo_async_client_factory(*args, **kwargs):
        return real_async_client_cls(transport=demo_transport, base_url="http://demo-app")

    # 3. Verify demo-app starts healthy
    with patch("app.services.health_checker.httpx.AsyncClient", side_effect=demo_async_client_factory):
        healthy_check = client.post(f"/api/v1/applications/{app_obj['id']}/check", headers=dev_headers)
    assert healthy_check.status_code == 200
    assert healthy_check.json()["status"] == "healthy"

    # 4. Inject controlled failure in demo-app
    from fastapi.testclient import TestClient as FastAPITestClient
    demo_sync_client = FastAPITestClient(demo_app)
    assert demo_sync_client.post("/simulate/crash").status_code == 200

    # 5. AegisOps detects unhealthy service -> fires alert -> auto-creates Incident
    with patch("app.services.health_checker.httpx.AsyncClient", side_effect=demo_async_client_factory):
        unhealthy_check = client.post(f"/api/v1/applications/{app_obj['id']}/check", headers=dev_headers)
    assert unhealthy_check.json()["status"] == "unhealthy"
    assert unhealthy_check.json()["last_http_status"] == 503

    incidents = client.get("/api/v1/incidents", headers=dev_headers).json()
    assert len(incidents) == 1
    inc_id = incidents[0]["id"]
    assert incidents[0]["status"] == "Detected"

    # 6. Correlate metrics into IncidentEvidence
    inv_res = client.post(f"/api/v1/incidents/{inc_id}/investigate", headers=dev_headers)
    assert inv_res.status_code == 200
    assert inv_res.json()["status"] == "Investigating"
    assert len(inv_res.json()["evidence"]) >= 1

    # 7. Run AI Root Cause Analysis (mocked Ollama output citing real evidence)
    llm_json = {
        "summary": "sample-payment-api returned HTTP 503 during health check.",
        "hypotheses": [
            {
                "cause": "Service entered degraded state due to simulated crash",
                "confidence": 0.91,
                "evidence_cited": ["HTTP 503 on /health"],
                "reasoning": "Health check failed immediately after crash injection.",
            }
        ],
        "uncertainty_notes": "Verify container logs before restarting.",
        "recommended_actions": [
            {
                "action": "Restart sample-payment-api container",
                "risk_level": "High",
                "rationale": "Restores clean service state.",
            }
        ],
    }
    mock_ollama_res = MagicMock()
    mock_ollama_res.raise_for_status.return_value = None
    mock_ollama_res.json.return_value = {"response": json.dumps(llm_json)}

    with patch("app.services.ai_analyzer.httpx.Client") as mock_sync_cls:
        mock_sync_cls.return_value.__enter__.return_value.post.return_value = mock_ollama_res
        ai_res = client.post("/api/v1/ai/analyze-incident", json={"incident_id": inc_id}, headers=dev_headers)
    assert ai_res.status_code == 200
    assert ai_res.json()["status"] == "completed"

    # 8. Request recovery, approve by Admin (non-self-approval), and execute
    rec_req = client.post(
        "/api/v1/recovery/requests",
        json={
            "project_id": proj["id"],
            "incident_id": inc_id,
            "application_id": app_obj["id"],
            "action_type": "restart_docker_container",
            "target_resource": "sample-payment-api",
            "dry_run": False,
        },
        headers=dev_headers,
    )
    assert rec_req.status_code == 201
    req_id = rec_req.json()["id"]

    assert client.post(f"/api/v1/recovery/requests/{req_id}/approve", headers=admin_headers).status_code == 200

    # Simulate Docker container.restart() restoring demo-app health
    mock_container = MagicMock()
    def _on_restart(timeout=15):
        assert demo_sync_client.post("/simulate/recover").status_code == 200

    mock_container.restart.side_effect = _on_restart
    mock_docker = MagicMock()
    mock_docker.containers.get.return_value = mock_container

    from app.main import app as main_app
    main_app.dependency_overrides[get_recovery_engine] = lambda: RecoveryExecutionEngine(
        docker_client_factory=lambda: mock_docker
    )
    try:
        with patch("app.services.health_checker.httpx.AsyncClient", side_effect=demo_async_client_factory):
            exec_res = client.post(f"/api/v1/recovery/requests/{req_id}/execute", headers=admin_headers)
        assert exec_res.status_code == 200
        assert exec_res.json()["status"] == "succeeded"
        assert exec_res.json()["verification_status"] == "healthy"
    finally:
        main_app.dependency_overrides.pop(get_recovery_engine, None)

    # 9. Verify Incident resolved and audit trail recorded
    final_inc = client.get(f"/api/v1/incidents/{inc_id}", headers=dev_headers).json()
    assert final_inc["status"] == "Resolved"
    assert final_inc["resolved_at"] is not None
    assert any(e["event_type"] == "recovery_executed" for e in final_inc["events"])
