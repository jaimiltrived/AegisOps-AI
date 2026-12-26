from app.core.security import create_access_token
from app.models.user import User, UserRole
from app.services.automation_engine import emit_and_process_event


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
    token = create_access_token(subject=user.id, role=user.role.value)
    return user, token


def test_automation_rules_crud_rbac_and_dry_run(client, db_session):
    _, admin_token = _create_user_token(db_session, "auto-admin@example.com", "autoadmin", UserRole.ADMINISTRATOR)
    _, viewer_token = _create_user_token(db_session, "auto-viewer@example.com", "autoviewer", UserRole.VIEWER)

    # Viewer cannot create rules
    denied = client.post(
        "/api/v1/automation/rules",
        headers={"Authorization": f"Bearer {viewer_token}"},
        json={
            "name": "Blocked Viewer Rule",
            "trigger_event": "app_health_failed",
            "actions": ["notify_owner"],
        },
    )
    assert denied.status_code == 403

    # Admin creates a project and an automation rule
    proj = client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"name": "Auto Ops Project"},
    ).json()

    rule_resp = client.post(
        "/api/v1/automation/rules",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "project_id": proj["id"],
            "name": "Auto Health Triage",
            "trigger_event": "app_health_failed",
            "actions": ["collect_evidence", "notify_owner", "propose_recovery"],
            "risk_level": "medium",
            "approval_policy": "require_approval",
            "cooldown_seconds": 120,
        },
    )
    assert rule_resp.status_code == 201
    rule_id = rule_resp.json()["id"]

    # Dry-run test executes safely without mutating recovery requests
    dry_resp = client.post(
        f"/api/v1/automation/rules/{rule_id}/test",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"dry_run": True, "payload": {"target_resource": "demo-app"}},
    )
    assert dry_resp.status_code == 200
    assert any(ex["rule_id"] == rule_id and ex["dry_run"] is True and ex["status"] == "completed" for ex in dry_resp.json())

    # Pause and toggle rule
    pause_resp = client.post(
        f"/api/v1/automation/rules/{rule_id}/pause",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert pause_resp.status_code == 200
    assert pause_resp.json()["paused"] is True

    toggle_resp = client.post(
        f"/api/v1/automation/rules/{rule_id}/toggle",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert toggle_resp.status_code == 200
    assert toggle_resp.json()["enabled"] is False


def test_event_dedupe_emergency_stop_and_scheduled_jobs(client, db_session):
    _, admin_token = _create_user_token(db_session, "auto-admin2@example.com", "autoadmin2", UserRole.ADMINISTRATOR)

    proj = client.post(
        "/api/v1/projects",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"name": "Dedupe Ops Project"},
    ).json()

    # First event processes normally
    ev1, ex1 = emit_and_process_event(
        db=db_session,
        event_type="app_health_failed",
        source="health_checker",
        project_id=proj["id"],
        dedupe_key="health:proj1:app1",
        payload={"target_resource": "demo-app"},
    )
    assert ev1.status == "processed"
    assert len(ex1) >= 1

    # Duplicate event within dedupe window is skipped
    ev2, ex2 = emit_and_process_event(
        db=db_session,
        event_type="app_health_failed",
        source="health_checker",
        project_id=proj["id"],
        dedupe_key="health:proj1:app1",
        payload={"target_resource": "demo-app"},
    )
    assert ev2.status == "skipped"
    assert ex2 == []

    # Emergency stop blocks subsequent events
    stop_resp = client.post(
        "/api/v1/automation/control/emergency-stop?enabled=true",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert stop_resp.status_code == 200
    assert stop_resp.json()["emergency_stop"] is True

    ev3, ex3 = emit_and_process_event(
        db=db_session,
        event_type="deployment_failed",
        source="github_webhook",
        project_id=proj["id"],
        dedupe_key="deploy:proj1:sha1",
        payload={"target_resource": "demo-app"},
    )
    assert ev3.status == "skipped"
    assert ex3 == []

    # Scheduled jobs list and manual trigger
    jobs = client.get(
        "/api/v1/automation/jobs",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert jobs.status_code == 200
    job_list = jobs.json()
    assert len(job_list) >= 4
    stale_job = next(j for j in job_list if j["job_type"] == "stale_incident_check")
    run_resp = client.post(
        f"/api/v1/automation/jobs/{stale_job['id']}/run",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert run_resp.status_code == 200
    assert run_resp.json()["last_status"] == "completed"
