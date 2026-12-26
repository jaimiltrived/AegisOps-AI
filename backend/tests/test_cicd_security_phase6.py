import hashlib
import hmac
import json
from unittest.mock import AsyncMock, MagicMock, patch

import httpx

from app.core.config import get_settings


def _auth_headers(client, email="cicd@aegisops.dev", username="cicd_user"):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": "DevSecOps Engineer",
            "password": "StrongPassword123!",
        },
    )
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_deployment_verification_success_and_failure_creates_incident(client):
    headers = _auth_headers(client, "dep1@aegisops.dev", "dep1")
    proj = client.post("/api/v1/projects", json={"name": "CICDProj"}, headers=headers).json()
    app_obj = client.post(
        "/api/v1/applications",
        json={
            "project_id": proj["id"],
            "name": "web-api",
            "environment": "production",
            "health_check_url": "http://localhost:8000/api/v1/health",
        },
        headers=headers,
    ).json()

    # 1. Healthy post-deployment verification via HMAC-SHA256 signed GitHub webhook
    webhook_secret = "test-github-webhook-secret"
    body_dict = {
        "project_id": proj["id"],
        "application_id": app_obj["id"],
        "repository": "jaimiltrived/AegisOps-AI",
        "branch": "main",
        "commit_sha": "abc1234567",
        "image_tag": "v0.6.0",
        "environment": "production",
        "build_status": "success",
        "deployment_status": "deployed",
    }
    raw_body = json.dumps(body_dict).encode("utf-8")
    sig = "sha256=" + hmac.new(webhook_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()

    settings = get_settings()
    orig_secret = settings.GITHUB_WEBHOOK_SECRET
    settings.GITHUB_WEBHOOK_SECRET = webhook_secret
    try:
        # Invalid signature rejected with 401
        bad_sig = client.post(
            "/api/v1/deployments/webhooks/github",
            content=raw_body,
            headers={
                "Content-Type": "application/json",
                "X-Hub-Signature-256": "sha256=deadbeef",
                "X-GitHub-Delivery": "deliv-1",
                "X-GitHub-Event": "deployment_status",
            },
        )
        assert bad_sig.status_code == 401

        ok_http = MagicMock()
        ok_http.status_code = 200
        with patch("app.services.health_checker.httpx.AsyncClient") as mock_http_cls:
            mock_http_cls.return_value.__aenter__.return_value.get = AsyncMock(return_value=ok_http)
            dep_ok = client.post(
                "/api/v1/deployments/webhooks/github",
                content=raw_body,
                headers={
                    "Content-Type": "application/json",
                    "X-Hub-Signature-256": sig,
                    "X-GitHub-Delivery": "deliv-1",
                    "X-GitHub-Event": "deployment_status",
                },
            )
        assert dep_ok.status_code == 201
        assert dep_ok.json()["health_verified"] is True
        assert dep_ok.json()["deployment_status"] == "verified"

        # Replay of same delivery ID rejected with 409
        replay = client.post(
            "/api/v1/deployments/webhooks/github",
            content=raw_body,
            headers={
                "Content-Type": "application/json",
                "X-Hub-Signature-256": sig,
                "X-GitHub-Delivery": "deliv-1",
                "X-GitHub-Event": "deployment_status",
            },
        )
        assert replay.status_code == 409
    finally:
        settings.GITHUB_WEBHOOK_SECRET = orig_secret

    # 2. Failed post-deployment verification -> auto-creates Incident
    with patch("app.services.health_checker.httpx.AsyncClient") as mock_http_cls:
        mock_instance = AsyncMock()
        mock_instance.get.side_effect = httpx.ConnectError("Connection refused")
        mock_http_cls.return_value.__aenter__.return_value = mock_instance

        dep_fail = client.post(
            "/api/v1/deployments",
            json={
                "project_id": proj["id"],
                "application_id": app_obj["id"],
                "repository": "jaimiltrived/AegisOps-AI",
                "branch": "main",
                "commit_sha": "deadbeef01",
                "image_tag": "v0.6.1-broken",
                "environment": "production",
                "build_status": "success",
                "deployment_status": "deployed",
            },
            headers=headers,
        )
    assert dep_fail.status_code == 201
    assert dep_fail.json()["health_verified"] is False

    incidents = client.get("/api/v1/incidents", headers=headers).json()
    assert any("deadbee" in inc["title"] and inc["detection_source"] == "cicd_verification" for inc in incidents)


def test_trivy_scan_parsing_and_unavailable_handling(client):
    headers = _auth_headers(client, "sec1@aegisops.dev", "sec1")
    proj = client.post("/api/v1/projects", json={"name": "SecProj"}, headers=headers).json()

    trivy_output = {
        "Results": [
            {
                "Target": "aegisops-backend:v0.6.0",
                "Vulnerabilities": [
                    {
                        "VulnerabilityID": "CVE-2026-0001",
                        "PkgName": "openssl",
                        "InstalledVersion": "3.0.1",
                        "FixedVersion": "3.0.2",
                        "Severity": "CRITICAL",
                        "Title": "Sample OpenSSL issue",
                    },
                    {
                        "VulnerabilityID": "CVE-2026-0002",
                        "PkgName": "curl",
                        "InstalledVersion": "8.0.0",
                        "FixedVersion": "8.1.0",
                        "Severity": "HIGH",
                        "Title": "Sample curl issue",
                    },
                ],
            }
        ]
    }

    mock_proc = MagicMock()
    mock_proc.returncode = 0
    mock_proc.stdout = json.dumps(trivy_output)

    with patch("app.services.trivy_scanner.subprocess.run", return_value=mock_proc):
        scan_res = client.post(
            "/api/v1/security/scans",
            json={"project_id": proj["id"], "target": "aegisops-backend:v0.6.0", "scan_type": "container_image"},
            headers=headers,
        )
    assert scan_res.status_code == 201
    data = scan_res.json()
    assert data["status"] == "completed"
    assert data["critical_count"] == 1
    assert data["high_count"] == 1
    assert len(data["vulnerabilities"]) == 2
    assert data["vulnerabilities"][0]["is_confirmed_exploitable"] is False

    # Trivy CLI missing -> graceful status="unavailable"
    with patch("app.services.trivy_scanner.subprocess.run", side_effect=FileNotFoundError()):
        unavail_res = client.post(
            "/api/v1/security/scans",
            json={"project_id": proj["id"], "target": "nginx:alpine", "scan_type": "container_image"},
            headers=headers,
        )
    assert unavail_res.status_code == 201
    assert unavail_res.json()["status"] == "unavailable"
