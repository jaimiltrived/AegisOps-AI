def _register_and_login(client, email: str, username: str) -> str:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "username": username,
            "full_name": username,
            "password": "StrongPassword123!",
        },
    )
    assert reg.status_code == 201
    return reg.json()["access_token"]


def test_generate_project_k8s_manifests_and_authorization(client):
    owner_token = _register_and_login(client, "k8s-owner@example.com", "k8sowner")
    other_token = _register_and_login(client, "k8s-other@example.com", "k8sother")

    proj_resp = client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={"name": "Payments Platform", "description": "Core billing"},
    )
    assert proj_resp.status_code == 201
    project_id = proj_resp.json()["id"]

    app_resp = client.post(
        "/api/v1/applications",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "project_id": project_id,
            "name": "Billing API",
            "environment": "production",
            "health_check_url": "http://billing-api:8080/healthz",
        },
    )
    assert app_resp.status_code == 201

    gen_resp = client.post(
        f"/api/v1/projects/{project_id}/generate-k8s",
        headers={"Authorization": f"Bearer {owner_token}"},
        json={
            "namespace": "payments-prod",
            "image": "ghcr.io/example/billing:1.4.0",
            "replicas": 3,
            "port": 8080,
            "enable_ingress": True,
            "ingress_host": "billing.example.com",
        },
    )
    assert gen_resp.status_code == 200
    body = gen_resp.json()
    assert body["project_id"] == project_id
    assert body["namespace"] == "payments-prod"
    kinds = [m["kind"] for m in body["manifests"]]
    assert kinds == ["Namespace", "Deployment", "Service", "Ingress"]
    assert "path: /healthz" in body["combined_yaml"]
    assert "runAsNonRoot: true" in body["combined_yaml"]
    assert "replicas: 3" in body["combined_yaml"]
    assert "host: billing.example.com" in body["combined_yaml"]

    forbidden = client.post(
        f"/api/v1/projects/{project_id}/generate-k8s",
        headers={"Authorization": f"Bearer {other_token}"},
        json={"namespace": "default"},
    )
    assert forbidden.status_code == 403
