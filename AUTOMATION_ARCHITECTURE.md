# AegisOps AI — Automation Engine & Classic Enterprise UI

## 1. Automation Engine Architecture

AegisOps AI implements a centralized, event-driven and scheduled automation engine in `backend/app/services/automation_engine.py`, exposed via `/api/v1/automation/*` (`backend/app/api/v1/automation.py`), and persisted in Alembic migration `0009_automation_engine.py`.

### Persistent Models (`backend/app/models/automation.py`)
- **`AutomationRule`**: Configurable rules with `trigger_event`, `conditions_json`, allowlisted `actions_json` (`collect_evidence`, `run_ai_rca`, `notify_owner`, `propose_recovery`), `risk_level`, `approval_policy`, `cooldown_seconds`, `timeout_seconds`, `max_retries`, `enabled`, and `paused`.
- **`AutomationEvent`**: Persistent event log with `dedupe_key` (60-second deduplication window) and processing status (`pending`, `processed`, `skipped`, `failed`).
- **`AutomationExecution`**: Step-by-step execution trace (`steps_json`), `dry_run` flag, `trigger_reason`, and status (`running`, `completed`, `waiting_approval`, `failed`, `skipped`).
- **`ScheduledJob`**: Persistent job definitions (`health_check`, `k8s_check`, `stale_incident_check`, `daily_summary`, `weekly_report`) with DB-level `is_running` concurrency lock.
- **`AutomationControl`**: Global `emergency_stop` and `global_paused` kill switches.

### Safety Controls
- **No arbitrary AI commands**: Rules can only invoke allowlisted pipeline steps (`collect_evidence`, `run_ai_rca`, `notify_owner`, `propose_recovery`).
- **Human-in-the-loop recovery**: `propose_recovery` creates a `RecoveryRequest` with `requires_approval=True` and marks the execution `waiting_approval`.
- **RBAC & Emergency Stop**: Viewers receive HTTP `403` on rule/control mutations; `emergency_stop=true` or `global_paused=true` halts event processing and scheduled runs immediately.

## 2. Classic Enterprise UI & Theme System
- **ThemeProvider (`frontend/src/context/ThemeContext.tsx`)**: Supports `light`, `dark`, and `system` (following `prefers-color-scheme`), persisted in `localStorage` (`aegisops_theme`).
- **Navbar Theme Selector (`frontend/src/components/Navbar.tsx`)**: Accessible Light / Dark / System switcher.
- **Automation Center (`frontend/src/components/monitoring/AutomationPanel.tsx`)**: Rule Builder, Enable/Pause/Dry-Run controls, Scheduled Jobs runner, Execution History timeline, and Emergency Stop button.

## 3. Configuration
- `AUTOMATION_SCHEDULER_ENABLED` (default `true`; automatically disabled when `PYTEST_CURRENT_TEST` is set).
- `AUTOMATION_SCHEDULER_TICK_SECONDS` (default `30`, minimum `10`).
