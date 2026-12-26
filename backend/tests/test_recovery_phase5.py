from unittest.mock import AsyncMock, MagicMock, patch

from app.api.v1.recovery import get_recovery_engine
from app.core.security import hash_password
from app.main import app
from app.models.user import User, UserRole
from app.services.recovery_engine import RecoveryExecutionEngine, emergency_control


def _register_and_login(client, email, username):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": "Recovery User",
            "password": "StrongPassword123!",
        },
    )
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_disallowed_action_and_unsafe_target_rejected(client):
    headers = _register_and_login(client, "rec1@aegisops.dev", "rec1")
    proj = client.post("/api/v1/projects", json={"name": "RecProj"}, headers=headers).json()

    bad_action = client.post(
        "/api/v1/recovery/requests",
        json={
            "project_id": proj["id"],
            "action_type": "arbitrary_shell_exec",
            "target_resource": "payment-api",
        },
        headers=headers,
    )
    assert bad_action.status_code == 400

    bad_target = client.post(
        "/api/v1/recovery/requests",
        json={
            "project_id": proj["id"],
            "action_type": "restart_docker_container",
            "target_resource": "payment-api; rm -rf /",
        },
        headers=headers,
    )
    assert bad_target.status_code == 400

    # Unregistered container name is blocked by project allowlist
    unregistered = client.post(
        "/api/v1/recovery/requests",
        json={
            "project_id": proj["id"],
            "action_type": "restart_docker_container",
            "target_resource": "unregistered-container",
        },
        headers=headers,
    )
    assert unregistered.status_code == 403


def test_approval_rbac_duplicate_prevention_and_dry_run(client, db_session):
    dev_headers = _register_and_login(client, "dev_rec@aegisops.dev", "dev_rec")
    proj = client.post("/api/v1/projects", json={"name": "ProdProj"}, headers=dev_headers).json()
    client.post(
        "/api/v1/applications",
        json={"project_id": proj["id"], "name": "payment-api", "environment": "production"},
        headers=dev_headers,
    )

    # High-impact action requires approval
    req_res = client.post(
        "/api/v1/recovery/requests",
        json={
            "project_id": proj["id"],
            "action_type": "restart_docker_container",
            "target_resource": "payment-api",
            "dry_run": False,
        },
        headers=dev_headers,
    )
    assert req_res.status_code == 201
    req_id = req_res.json()["id"]
    assert req_res.json()["approval_status"] == "pending_approval"

    # Duplicate active request rejected with 409
    dup_res = client.post(
        "/api/v1/recovery/requests",
        json={
            "project_id": proj["id"],
            "action_type": "restart_docker_container",
            "target_resource": "payment-api",
            "dry_run": False,
        },
        headers=dev_headers,
    )
    assert dup_res.status_code == 409

    # Cannot execute before approval (403)
    unapproved_exec = client.post(f"/api/v1/recovery/requests/{req_id}/execute", headers=dev_headers)
    assert unapproved_exec.status_code == 403

    # Developer cannot approve (403)
    dev_approve = client.post(f"/api/v1/recovery/requests/{req_id}/approve", headers=dev_headers)
    assert dev_approve.status_code == 403

    # Dry-run request auto-approves and passes without touching Docker
    dry_res = client.post(
        "/api/v1/recovery/requests",
        json={
            "project_id": proj["id"],
            "action_type": "restart_docker_container",
            "target_resource": "payment-api-dry",
            "dry_run": True,
        },
        headers=dev_headers,
    )
    assert dry_res.status_code == 201
    dry_id = dry_res.json()["id"]
    dry_exec = client.post(f"/api/v1/recovery/requests/{dry_id}/execute", headers=dev_headers)
    assert dry_exec.status_code == 200
    assert dry_exec.json()["status"] == "dry_run_passed"


def test_admin_approve_docker_restart_and_health_verification(client, db_session):
    dev_headers = _register_and_login(client, "dev_req@aegisops.dev", "dev_req")
    admin = User(
        email="sre_admin@aegisops.dev",
        username="sre_admin",
        full_name="SRE Admin",
        hashed_password=hash_password("AdminPassword123!"),
        role=UserRole.ADMINISTRATOR,
    )
    db_session.add(admin)
    db_session.commit()

    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "sre_admin@aegisops.dev", "password": "AdminPassword123!"},
    )
    admin_headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

    proj = client.post("/api/v1/projects", json={"name": "HealProj"}, headers=dev_headers).json()
    app_obj = client.post(
        "/api/v1/applications",
        json={
            "project_id": proj["id"],
            "name": "payment-api",
            "environment": "production",
            "health_check_url": "http://localhost:8000/api/v1/health",
        },
        headers=dev_headers,
    ).json()
    inc = client.post(
        "/api/v1/incidents",
        json={"project_id": proj["id"], "application_id": app_obj["id"], "title": "Payment API Down", "severity": "Critical"},
        headers=dev_headers,
    ).json()

    req_id = client.post(
        "/api/v1/recovery/requests",
        json={
            "project_id": proj["id"],
            "incident_id": inc["id"],
            "application_id": app_obj["id"],
            "action_type": "restart_docker_container",
            "target_resource": "payment-api",
            "dry_run": False,
        },
        headers=dev_headers,
    ).json()["id"]

    # Admin approves another user's request (self-approval is blocked)
    assert client.post(f"/api/v1/recovery/requests/{req_id}/approve", headers=admin_headers).status_code == 200

    # Admin cannot approve their own request (use a second registered app to avoid duplicate 409)
    client.post(
        "/api/v1/applications",
        json={"project_id": proj["id"], "name": "billing-api", "environment": "production"},
        headers=admin_headers,
    )
    own_req_id = client.post(
        "/api/v1/recovery/requests",
        json={
            "project_id": proj["id"],
            "action_type": "restart_docker_container",
            "target_resource": "billing-api",
            "dry_run": False,
        },
        headers=admin_headers,
    ).json()["id"]
    assert client.post(f"/api/v1/recovery/requests/{own_req_id}/approve", headers=admin_headers).status_code == 403

    # Mock Docker container restart + healthy post-recovery HTTP check
    mock_container = MagicMock()
    mock_docker = MagicMock()
    mock_docker.containers.get.return_value = mock_container

    app.dependency_overrides[get_recovery_engine] = lambda: RecoveryExecutionEngine(
        docker_client_factory=lambda: mock_docker
    )
    try:
        mock_http_res = MagicMock()
        mock_http_res.status_code = 200
        with patch("app.services.health_checker.httpx.AsyncClient") as mock_http_cls:
            mock_http_cls.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_http_res)
            exec_res = client.post(f"/api/v1/recovery/requests/{req_id}/execute", headers=admin_headers)

        assert exec_res.status_code == 200
        data = exec_res.json()
        assert data["status"] == "succeeded"
        assert data["verification_status"] == "healthy"
        mock_container.restart.assert_called_once()

        # Verify incident automatically resolved after verified recovery
        inc_after = client.get(f"/api/v1/incidents/{inc['id']}", headers=admin_headers).json()
        assert inc_after["status"] == "Resolved"
    finally:
        app.dependency_overrides.pop(get_recovery_engine, None)


def test_emergency_kill_switch_blocks_execution(client, db_session):
    admin = User(
        email="kill_admin@aegisops.dev",
        username="kill_admin",
        full_name="Kill Admin",
        hashed_password=hash_password("AdminPassword123!"),
        role=UserRole.ADMINISTRATOR,
    )
    db_session.add(admin)
    db_session.commit()
    admin_headers = {
        "Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'email': 'kill_admin@aegisops.dev', 'password': 'AdminPassword123!'}).json()['access_token']}"
    }
    proj = client.post("/api/v1/projects", json={"name": "KillProj"}, headers=admin_headers).json()
    req_id = client.post(
        "/api/v1/recovery/requests",
        json={"project_id": proj["id"], "action_type": "run_health_check", "target_resource": "api"},
        headers=admin_headers,
    ).json()["id"]

    client.post("/api/v1/recovery/emergency-stop", json={"disabled": True}, headers=admin_headers)
    try:
        blocked = client.post(f"/api/v1/recovery/requests/{req_id}/execute", headers=admin_headers)
        assert blocked.status_code == 503
    finally:
        emergency_control.set_disabled(False)
