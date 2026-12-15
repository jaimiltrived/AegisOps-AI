from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from docker.errors import DockerException

from app.api.v1.monitoring import get_docker_service, get_prometheus_service
from app.main import app
from app.services.docker_monitor import DockerMonitorService
from app.services.prometheus_client import PrometheusService


def _auth_headers(client, email="owner@aegisops.dev", username="owner_user"):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": "Project Owner",
            "password": "StrongPassword123!",
        },
    )
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_project_crud_and_ownership_authorization(client):
    owner_headers = _auth_headers(client, "owner1@aegisops.dev", "owner1")
    other_headers = _auth_headers(client, "other@aegisops.dev", "other_user")

    create_res = client.post(
        "/api/v1/projects",
        json={"name": "Payments Platform", "description": "Core billing services"},
        headers=owner_headers,
    )
    assert create_res.status_code == 201
    project_id = create_res.json()["id"]

    # Owner can read & update
    get_res = client.get(f"/api/v1/projects/{project_id}", headers=owner_headers)
    assert get_res.status_code == 200
    assert get_res.json()["name"] == "Payments Platform"

    # Non-owner is blocked with 403
    forbidden_res = client.get(f"/api/v1/projects/{project_id}", headers=other_headers)
    assert forbidden_res.status_code == 403

    # Owner can delete
    del_res = client.delete(f"/api/v1/projects/{project_id}", headers=owner_headers)
    assert del_res.status_code == 204


def test_application_crud_and_health_check_timeout_triggers_alert(client):
    headers = _auth_headers(client, "app_owner@aegisops.dev", "app_owner")
    proj = client.post("/api/v1/projects", json={"name": "API Suite"}, headers=headers).json()

    app_res = client.post(
        "/api/v1/applications",
        json={
            "project_id": proj["id"],
            "name": "checkout-api",
            "environment": "production",
            "health_check_url": "http://localhost:9999/health",
            "monitoring_interval_seconds": 30,
        },
        headers=headers,
    )
    assert app_res.status_code == 201
    app_id = app_res.json()["id"]

    # Mock httpx timeout -> application becomes unhealthy and triggers app_unavailable alert
    with patch("app.services.health_checker.httpx.AsyncClient") as mock_client_cls:
        mock_instance = AsyncMock()
        mock_instance.get.side_effect = httpx.TimeoutException("Timed out")
        mock_client_cls.return_value.__aenter__.return_value = mock_instance

        check_res = client.post(f"/api/v1/applications/{app_id}/check", headers=headers)
        assert check_res.status_code == 200
        assert check_res.json()["status"] == "unhealthy"

    alerts = client.get("/api/v1/monitoring/alerts", headers=headers).json()
    assert len(alerts) >= 1
    assert alerts[0]["status"] == "firing"
    assert "checkout-api" in alerts[0]["title"]


def test_docker_unavailable_handled_gracefully(client):
    headers = _auth_headers(client, "docker_user@aegisops.dev", "docker_user")

    def failing_factory():
        raise DockerException("Cannot connect to Docker daemon")

    app.dependency_overrides[get_docker_service] = lambda: DockerMonitorService(
        client_factory=failing_factory
    )
    try:
        res = client.get("/api/v1/monitoring/containers", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["available"] is False
        assert data["containers"] == []
        assert "Docker daemon unavailable" in data["error"]
    finally:
        app.dependency_overrides.pop(get_docker_service, None)


def test_docker_metric_parsing_and_restart_alert(client):
    headers = _auth_headers(client, "docker_ok@aegisops.dev", "docker_ok")

    mock_container = MagicMock()
    mock_container.short_id = "abc123def456"
    mock_container.name = "payment-worker"
    mock_container.status = "running"
    mock_container.image.tags = ["aegisops/payment-worker:latest"]
    mock_container.attrs = {
        "RestartCount": 5,
        "State": {"Health": {"Status": "healthy"}},
    }
    mock_container.stats.return_value = {
        "cpu_stats": {
            "cpu_usage": {"total_usage": 200_000_000, "percpu_usage": [100_000_000, 100_000_000]},
            "system_cpu_usage": 1_000_000_000,
            "online_cpus": 2,
        },
        "precpu_stats": {
            "cpu_usage": {"total_usage": 100_000_000},
            "system_cpu_usage": 500_000_000,
        },
        "memory_stats": {
            "usage": 256 * 1024 * 1024,
            "limit": 1024 * 1024 * 1024,
            "stats": {"cache": 0},
        },
    }

    mock_docker_client = MagicMock()
    mock_docker_client.ping.return_value = True
    mock_docker_client.containers.list.return_value = [mock_container]

    app.dependency_overrides[get_docker_service] = lambda: DockerMonitorService(
        client_factory=lambda: mock_docker_client
    )
    try:
        res = client.get("/api/v1/monitoring/containers", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["available"] is True
        assert len(data["containers"]) == 1
        c = data["containers"][0]
        assert c["name"] == "payment-worker"
        assert c["cpu_percent"] == 40.0
        assert c["memory_usage_mb"] == 256.0
        assert c["memory_percent"] == 25.0
        assert c["restart_count"] == 5

        alerts = client.get("/api/v1/monitoring/alerts", headers=headers).json()
        assert any("Restarting" in a["title"] for a in alerts)
    finally:
        app.dependency_overrides.pop(get_docker_service, None)


def test_prometheus_parsing_and_unavailable_handling(client):
    headers = _auth_headers(client, "prom_user@aegisops.dev", "prom_user")

    prom_svc = PrometheusService(base_url="http://127.0.0.1:59999", timeout=0.2)
    app.dependency_overrides[get_prometheus_service] = lambda: prom_svc
    try:
        res = client.get("/api/v1/monitoring/prometheus", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["available"] is False
        assert data["cpu_usage_percent"] is None
    finally:
        app.dependency_overrides.pop(get_prometheus_service, None)


def test_alert_rule_creation_and_listing(client):
    headers = _auth_headers(client, "rules_user@aegisops.dev", "rules_user")
    create_res = client.post(
        "/api/v1/monitoring/rules",
        json={
            "name": "Custom Latency Rule",
            "metric_type": "cpu_percent",
            "operator": "gt",
            "threshold": 80.0,
            "severity": "Medium",
        },
        headers=headers,
    )
    assert create_res.status_code == 201
    rules = client.get("/api/v1/monitoring/rules", headers=headers).json()
    assert any(r["name"] == "Custom Latency Rule" for r in rules)
