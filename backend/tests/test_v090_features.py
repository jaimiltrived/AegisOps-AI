from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

from app.api.v1.kubernetes import get_k8s_service
from app.api.v1.recovery import get_recovery_engine
from app.core.security import hash_password, hash_token
from app.main import app
from app.models.notifications_auth import PasswordResetToken
from app.models.user import User, UserRole
from app.services.k8s_monitor import KubernetesService
from app.services.recovery_engine import RecoveryExecutionEngine


def _register_user(client, email="v090@aegisops.dev", username="v090_user"):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": "v090 Engineer",
            "password": "StrongPassword123!",
        },
    )
    return {"Authorization": f"Bearer {res.json()['access_token']}"}, res.json()["user"]["id"]


def test_notifications_created_on_incident_and_authorized_per_user(client):
    owner_headers, _ = _register_user(client, "notif_owner@aegisops.dev", "notif_owner")
    other_headers, _ = _register_user(client, "notif_other@aegisops.dev", "notif_other")

    proj = client.post("/api/v1/projects", json={"name": "NotifProj"}, headers=owner_headers).json()
    client.post(
        "/api/v1/incidents",
        json={"project_id": proj["id"], "title": "Memory Pressure", "severity": "High"},
        headers=owner_headers,
    )

    owner_notifs = client.get("/api/v1/notifications", headers=owner_headers).json()
    assert len(owner_notifs) == 1
    assert owner_notifs[0]["is_read"] is False
    notif_id = owner_notifs[0]["id"]

    # Other user sees 0 notifications and cannot mark owner's notification read
    assert client.get("/api/v1/notifications", headers=other_headers).json() == []
    assert client.patch(f"/api/v1/notifications/{notif_id}/read", headers=other_headers).status_code == 403

    # Owner marks as read
    read_res = client.patch(f"/api/v1/notifications/{notif_id}/read", headers=owner_headers)
    assert read_res.status_code == 200
    assert read_res.json()["is_read"] is True


def test_password_reset_no_enumeration_single_use_and_rate_limit(client, db_session):
    headers, user_id = _register_user(client, "reset_user@aegisops.dev", "reset_user")

    # Non-existent email returns same 200 generic message (no enumeration)
    unknown_res = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "nobody@aegisops.dev"},
    )
    assert unknown_res.status_code == 200

    known_res = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "reset_user@aegisops.dev"},
    )
    assert known_res.status_code == 200
    assert unknown_res.json()["message"] == known_res.json()["message"]

    # Insert a known single-use token to test confirmation, refresh revocation & reuse rejection
    raw_token = "KnownSingleUseResetToken123456"
    db_session.add(
        PasswordResetToken(
            user_id=user_id,
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
            used=False,
        )
    )
    db_session.commit()

    confirm_res = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": raw_token, "new_password": "NewStrongPassword456!"},
    )
    assert confirm_res.status_code == 200

    # Token cannot be reused
    reuse_res = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": raw_token, "new_password": "AnotherPassword789!"},
    )
    assert reuse_res.status_code == 400

    # New password works for login
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "reset_user@aegisops.dev", "password": "NewStrongPassword456!"},
    )
    assert login_res.status_code == 200

    # Rate limit triggers after 5 requests
    for _ in range(5):
        client.post("/api/v1/auth/password-reset/request", json={"email": "rate@aegisops.dev"})
    rate_res = client.post("/api/v1/auth/password-reset/request", json={"email": "rate@aegisops.dev"})
    assert rate_res.status_code == 429


def test_kubernetes_monitoring_unavailable_and_mocked_recovery(client, db_session):
    dev_headers, _ = _register_user(client, "k8s_dev@aegisops.dev", "k8s_dev")
    admin = User(
        email="k8s_admin@aegisops.dev",
        username="k8s_admin",
        full_name="K8s Admin",
        hashed_password=hash_password("AdminPassword123!"),
        role=UserRole.ADMINISTRATOR,
    )
    db_session.add(admin)
    db_session.commit()
    admin_headers = {
        "Authorization": f"Bearer {client.post('/api/v1/auth/login', json={'email': 'k8s_admin@aegisops.dev', 'password': 'AdminPassword123!'}).json()['access_token']}"
    }

    # 1. Unavailable cluster handled gracefully
    def failing_core():
        raise RuntimeError("No kubeconfig")

    app.dependency_overrides[get_k8s_service] = lambda: KubernetesService(core_api_factory=failing_core)
    try:
        res = client.get("/api/v1/k8s/pods", headers=dev_headers)
        assert res.status_code == 200
        assert res.json()["available"] is False
    finally:
        app.dependency_overrides.pop(get_k8s_service, None)

    # 2. Controlled K8s pod restart with project app allowlist & admin approval
    proj = client.post("/api/v1/projects", json={"name": "K8sProj"}, headers=dev_headers).json()
    client.post(
        "/api/v1/applications",
        json={"project_id": proj["id"], "name": "api-pod-1", "environment": "production"},
        headers=dev_headers,
    )

    req_id = client.post(
        "/api/v1/recovery/requests",
        json={
            "project_id": proj["id"],
            "action_type": "restart_k8s_pod",
            "target_resource": "api-pod-1",
            "parameters": {"namespace": "aegisops"},
            "dry_run": False,
        },
        headers=dev_headers,
    ).json()["id"]

    assert client.post(f"/api/v1/recovery/requests/{req_id}/approve", headers=admin_headers).status_code == 200

    mock_core_api = MagicMock()
    k8s_svc = KubernetesService(core_api_factory=lambda: mock_core_api)
    app.dependency_overrides[get_recovery_engine] = lambda: RecoveryExecutionEngine(k8s_service=k8s_svc)
    try:
        exec_res = client.post(f"/api/v1/recovery/requests/{req_id}/execute", headers=admin_headers)
        assert exec_res.status_code == 200
        assert exec_res.json()["status"] == "succeeded"
        mock_core_api.delete_namespaced_pod.assert_called_once_with(
            name="api-pod-1", namespace="aegisops", _request_timeout=5
        )
    finally:
        app.dependency_overrides.pop(get_recovery_engine, None)
