# AegisOps AI — Security Audit Report (`v0.9.0`)

**Audit Date:** 2026-12-26  
**Scope:** Authentication, RBAC, JWT, Webhooks, Recovery Safety, Input Validation, Secrets, CORS, and Dependency Licenses.

---

## 1. Security Controls Verified

| Control | Status | Implementation Details |
| :--- | :--- | :--- |
| **Password Hashing** | **PASS** | `bcrypt` with per-password salt in `backend/app/core/security.py`. |
| **JWT & Refresh Token Rotation** | **PASS** | Short-lived access tokens (`type="access"`) + SHA-256 hashed refresh tokens in `refresh_tokens` table; rotated and revoked on `/refresh` and `/logout`. |
| **Backend RBAC Enforcement** | **PASS** | `require_roles(...)` in `deps.py`; `Administrator`, `Project Owner`, `DevOps Engineer`, `Developer`, `Viewer` enforced server-side. |
| **Project-Level Authorization** | **PASS** | `_get_authorized_project` enforces owner/Administrator access on Projects, Applications, Incidents, AI Analyses, Recovery Requests, Deployments, Security Scans, and Analytics. |
| **GitHub Webhook HMAC-SHA256** | **PASS** | `deployments.py` verifies `X-Hub-Signature-256` with `hmac.compare_digest`, validates `X-GitHub-Event`, and enforces `X-GitHub-Delivery` replay protection via `webhook_deliveries`. |
| **Self-Approval Prevention** | **PASS** | `recovery.py` blocks `req.requested_by_id == current_user.id` with `HTTP 403`. |
| **Recovery Allowlist & Concurrency** | **PASS** | Allowlisted `RECOVERY_ACTION_CATALOG`, `SAFE_RESOURCE_PATTERN` regex, project-registered container check, atomic `pending` → `executing` DB update (`409` on race), and global emergency kill switch (`503`). |
| **No Arbitrary Shell Execution** | **PASS** | `trivy_scanner.py` uses `subprocess.run(..., shell=False)` with `SAFE_TARGET_PATTERN`; `recovery_engine.py` uses Docker SDK only. |
| **Docker Socket Restriction** | **PASS** | `docker-compose.yml` uses `tecnativa/docker-socket-proxy:0.3.0` (`CONTAINERS=1`, `INFO=1`, `PING=1`, `POST=1` only). |
| **Password Reset Security** | **PASS** | SHA-256 hashed single-use tokens, 15m expiry, per-email/IP rate limiting, zero enumeration, refresh token revocation, no plaintext token logging. |
| **SQL Injection Protection** | **PASS** | All DB queries use SQLAlchemy ORM parameterized queries. |

---

## 2. Security Hardening Recommendations

1. **Docker Socket Exposure in Production:** Never mount `/var/run/docker.sock` directly into the `backend` container in production; use a read/restart-scoped Docker socket proxy.
2. **Default `JWT_SECRET_KEY` Guard:** `config.py` has a development fallback string (`dev-only-insecure-secret-change-me-32-chars-min`). Add a startup check that refuses to boot when `ENVIRONMENT=production` and `JWT_SECRET_KEY` is still the default value.
3. **Rate Limiting:** Add rate limiting (e.g., `slowapi`) on `/api/v1/auth/login` and `/api/v1/auth/register` before public internet exposure.
4. **Dependency Licensing:** `psycopg` is `LGPLv3` (compatible with MIT via dynamic import); all other inspected Python and Node dependencies are `MIT`, `Apache-2.0`, `BSD-3-Clause`, `ISC`, or `Unlicense`.
