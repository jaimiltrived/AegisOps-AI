from unittest.mock import patch

from app.core.security import create_access_token
from app.models.cicd_security import SecurityScan, Vulnerability
from app.models.user import User, UserRole


def _create_user_token(db_session, email: str, username: str, role: UserRole) -> tuple[User, str]:
    user = User(
        email=email,
        username=username,
        full_name=username,
        hashed_password="hashed-test-password",
        role=role,
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user, create_access_token(subject=user.id, role=user.role.value)


def test_ai_sre_tools_endpoints_and_unavailable_handling(client, db_session):
    _, token = _create_user_token(db_session, "aisre@example.com", "aisre", UserRole.DEVOPS_ENGINEER)
    _, other_token = _create_user_token(db_session, "other-ai@example.com", "otherai", UserRole.DEVELOPER)

    proj = client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "AI SRE Project"},
    ).json()

    inc = client.post(
        "/api/v1/incidents",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "project_id": proj["id"],
            "title": "Checkout 502 Errors",
            "severity": "Critical",
            "description": "Upstream timeout",
        },
    ).json()

    scan = SecurityScan(
        project_id=proj["id"],
        target="checkout:1.0.0",
        scan_type="image",
        scanner="trivy",
        status="completed",
        critical_count=1,
    )
    db_session.add(scan)
    db_session.flush()
    db_session.add(
        Vulnerability(
            scan_id=scan.id,
            vulnerability_id="CVE-2025-0001",
            package_name="openssl",
            installed_version="3.0.1",
            fixed_version="3.0.15",
            severity="CRITICAL",
            title="OpenSSL buffer issue",
        )
    )
    db_session.commit()

    # 1. Copilot
    with patch(
        "app.services.ai_sre_tools.AISREToolsService._invoke_json_prompt",
        return_value=(
            {
                "answer": "Checkout 502 Errors is currently open.",
                "cited_records": ["Checkout 502 Errors"],
                "confidence": 0.9,
                "limitations": "Logs not attached yet.",
            },
            None,
        ),
    ):
        cp = client.post(
            "/api/v1/ai/copilot",
            headers={"Authorization": f"Bearer {token}"},
            json={"question": "What is failing?", "incident_id": inc["id"]},
        )
        assert cp.status_code == 200
        assert cp.json()["status"] == "completed"
        assert "Checkout 502" in cp.json()["answer"]

    # 2. Postmortem
    with patch(
        "app.services.ai_sre_tools.AISREToolsService._invoke_json_prompt",
        return_value=(
            {
                "title": "Postmortem: Checkout 502",
                "executive_summary": "Upstream timeouts caused 502s.",
                "root_cause": "Upstream pool exhaustion.",
                "timeline_summary": ["Detected at T0"],
                "recovery_actions_taken": ["Restart proposed"],
                "action_items": ["Increase upstream pool"],
            },
            None,
        ),
    ):
        pm = client.post(
            "/api/v1/ai/postmortem",
            headers={"Authorization": f"Bearer {token}"},
            json={"incident_id": inc["id"]},
        )
        assert pm.status_code == 200
        assert pm.json()["status"] == "completed"
        assert "# Postmortem: Checkout 502" in pm.json()["markdown_report"]

    # 3. Log summary
    with patch(
        "app.services.ai_sre_tools.AISREToolsService._invoke_json_prompt",
        return_value=(
            {
                "summary": "Repeated upstream timeout errors.",
                "anomalies": ["502 Bad Gateway burst"],
                "affected_components": ["checkout-api"],
                "recommended_checks": ["Inspect upstream latency"],
            },
            None,
        ),
    ):
        ls = client.post(
            "/api/v1/ai/log-summary",
            headers={"Authorization": f"Bearer {token}"},
            json={"project_id": proj["id"], "incident_id": inc["id"]},
        )
        assert ls.status_code == 200
        assert ls.json()["status"] == "completed"

    # 4. Security triage
    with patch(
        "app.services.ai_sre_tools.AISREToolsService._invoke_json_prompt",
        return_value=(
            {
                "risk_summary": "1 critical OpenSSL CVE found.",
                "priority_items": [
                    {
                        "vulnerability_id": "CVE-2025-0001",
                        "package_name": "openssl",
                        "severity": "CRITICAL",
                        "recommendation": "Upgrade openssl to 3.0.15",
                    }
                ],
                "limitations": "Runtime exploitability unverified.",
            },
            None,
        ),
    ):
        st = client.post(
            "/api/v1/ai/security-triage",
            headers={"Authorization": f"Bearer {token}"},
            json={"project_id": proj["id"]},
        )
        assert st.status_code == 200
        assert st.json()["priority_items"][0]["vulnerability_id"] == "CVE-2025-0001"

    # 5. Runbook + Ollama unavailable handling + authorization check
    with patch(
        "app.services.ai_sre_tools.AISREToolsService._invoke_json_prompt",
        return_value=(None, "Ollama unavailable: connection refused"),
    ):
        rb = client.post(
            "/api/v1/ai/runbook",
            headers={"Authorization": f"Bearer {token}"},
            json={"project_id": proj["id"], "scenario": "502 recovery"},
        )
        assert rb.status_code == 200
        assert rb.json()["status"] == "unavailable"

    forbidden = client.post(
        "/api/v1/ai/postmortem",
        headers={"Authorization": f"Bearer {other_token}"},
        json={"incident_id": inc["id"]},
    )
    assert forbidden.status_code == 403


def test_ai_sre_extended_endpoints(client, db_session):
    _, token = _create_user_token(db_session, "aiext@example.com", "aiext", UserRole.DEVOPS_ENGINEER)

    proj = client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Extended AI Project"},
    ).json()

    # Deployment risk
    with patch(
        "app.services.ai_sre_tools.AISREToolsService._invoke_json_prompt",
        return_value=(
            {
                "risk_score": 42,
                "risk_level": "Medium",
                "summary": "Moderate deployment risk.",
                "risk_factors": ["1 open incident"],
                "pre_deploy_checks": ["Verify health endpoint"],
                "rollback_readiness": "Ready",
            },
            None,
        ),
    ):
        dr = client.post(
            "/api/v1/ai/deployment-risk",
            headers={"Authorization": f"Bearer {token}"},
            json={"project_id": proj["id"]},
        )
        assert dr.status_code == 200
        assert dr.json()["risk_score"] == 42

    # Capacity advisor
    with patch(
        "app.services.ai_sre_tools.AISREToolsService._invoke_json_prompt",
        return_value=(
            {
                "summary": "CPU utilization is low.",
                "rightsizing_recommendations": ["Reduce replica count from 4 to 2"],
                "estimated_monthly_savings_note": "Estimated local savings only.",
                "limitations": "Based on 24h window.",
            },
            None,
        ),
    ):
        ca = client.post(
            "/api/v1/ai/capacity-advisor",
            headers={"Authorization": f"Bearer {token}"},
            json={"project_id": proj["id"]},
        )
        assert ca.status_code == 200
        assert ca.json()["status"] == "completed"

    # Alert tuning
    with patch(
        "app.services.ai_sre_tools.AISREToolsService._invoke_json_prompt",
        return_value=(
            {
                "summary": "No flapping rules detected.",
                "noisy_rules": [],
                "tuning_recommendations": ["Keep 300s cooldown"],
            },
            None,
        ),
    ):
        at = client.post(
            "/api/v1/ai/alert-tuning",
            headers={"Authorization": f"Bearer {token}"},
            json={"project_id": proj["id"]},
        )
        assert at.status_code == 200
        assert at.json()["status"] == "completed"

    # Reliability brief
    with patch(
        "app.services.ai_sre_tools.AISREToolsService._invoke_json_prompt",
        return_value=(
            {
                "headline": "Service reliability stable.",
                "slo_status": "Within target",
                "key_wins": ["100% recovery verification"],
                "top_risks": ["None"],
                "priorities": ["Enable automated canary checks"],
            },
            None,
        ),
    ):
        rb = client.post(
            "/api/v1/ai/reliability-brief",
            headers={"Authorization": f"Bearer {token}"},
            json={"project_id": proj["id"]},
        )
        assert rb.status_code == 200
        assert rb.json()["headline"] == "Service reliability stable."
