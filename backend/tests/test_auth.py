from app.core.security import hash_password
from app.models.user import User, UserRole


def _register_sample_user(client, email="sre@aegisops.dev", username="sre_user"):
    return client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": "SRE Engineer",
            "password": "StrongPassword123!",
        },
    )


def test_register_and_get_me(client):
    reg_res = _register_sample_user(client)
    assert reg_res.status_code == 201
    reg_data = reg_res.json()
    assert "access_token" in reg_data
    assert "refresh_token" in reg_data
    assert reg_data["user"]["email"] == "sre@aegisops.dev"
    assert reg_data["user"]["role"] == "Developer"

    me_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {reg_data['access_token']}"},
    )
    assert me_res.status_code == 200
    assert me_res.json()["username"] == "sre_user"


def test_duplicate_email_rejected(client):
    first = _register_sample_user(client)
    assert first.status_code == 201

    second = _register_sample_user(client, email="sre@aegisops.dev", username="other_user")
    assert second.status_code == 409


def test_login_success_and_invalid_password(client):
    _register_sample_user(client)

    bad_res = client.post(
        "/api/v1/auth/login",
        json={"email": "sre@aegisops.dev", "password": "WrongPassword!"},
    )
    assert bad_res.status_code == 401

    ok_res = client.post(
        "/api/v1/auth/login",
        json={"email": "sre@aegisops.dev", "password": "StrongPassword123!"},
    )
    assert ok_res.status_code == 200
    assert "access_token" in ok_res.json()


def test_refresh_token_rotation_and_logout_revocation(client):
    reg_res = _register_sample_user(client)
    tokens = reg_res.json()

    refresh_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh_res.status_code == 200
    new_tokens = refresh_res.json()
    assert new_tokens["refresh_token"] != tokens["refresh_token"]

    # Old refresh token must be revoked after rotation
    reuse_res = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert reuse_res.status_code == 401

    # Logout revokes the active refresh token
    logout_res = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": new_tokens["refresh_token"]},
        headers={"Authorization": f"Bearer {new_tokens['access_token']}"},
    )
    assert logout_res.status_code == 200

    after_logout = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": new_tokens["refresh_token"]},
    )
    assert after_logout.status_code == 401


def test_rbac_admin_endpoint_enforcement(client, db_session):
    reg_res = _register_sample_user(client)
    dev_token = reg_res.json()["access_token"]

    forbidden = client.get(
        "/api/v1/auth/admin-check",
        headers={"Authorization": f"Bearer {dev_token}"},
    )
    assert forbidden.status_code == 403

    admin = User(
        email="admin@aegisops.dev",
        username="root_admin",
        full_name="Root Admin",
        hashed_password=hash_password("AdminPassword123!"),
        role=UserRole.ADMINISTRATOR,
    )
    db_session.add(admin)
    db_session.commit()

    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@aegisops.dev", "password": "AdminPassword123!"},
    )
    admin_token = login_res.json()["access_token"]

    allowed = client.get(
        "/api/v1/auth/admin-check",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert allowed.status_code == 200


def test_dashboard_overview_requires_auth_and_marks_demo_mode(client):
    unauth = client.get("/api/v1/dashboard/overview")
    assert unauth.status_code == 401

    reg_res = _register_sample_user(client)
    token = reg_res.json()["access_token"]

    res = client.get(
        "/api/v1/dashboard/overview",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["demo_mode"] is True
    assert data["database_status"] == "healthy"
    assert data["authenticated_user_count"] >= 1
    assert len(data["demo_metrics_series"]) > 0
