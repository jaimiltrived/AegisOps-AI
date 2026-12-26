# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :--- |
| `0.7.x` / `0.8.x` | Yes |
| `< 0.7.0` | No |

## Reporting a Vulnerability

If you discover a security vulnerability in **AegisOps AI**, please **do not** open a public GitHub issue.

Instead, report it privately to the maintainer:
- **Maintainer:** Jaimil Trivedi
- **GitHub:** https://github.com/jaimiltrived

Please include:
1. A clear description of the vulnerability and potential impact.
2. Steps to reproduce or a minimal proof of concept.
3. Any suggested remediation if known.

## Security Design Principles

- **No Unrestricted Shell Execution:** AI models never execute shell commands. All recovery actions pass through an allowlisted execution engine (`RecoveryExecutionEngine`).
- **Human-in-the-Loop Approvals:** High-impact recovery actions require explicit approval from a different authorized user (`Administrator`, `Project Owner`, or `DevOps Engineer`). Self-approval is blocked (`HTTP 403`).
- **Webhook Verification:** GitHub webhooks require `X-Hub-Signature-256` HMAC-SHA256 verification and `X-GitHub-Delivery` replay protection.
- **Zero Secrets in Source:** All secrets (`JWT_SECRET_KEY`, `DATABASE_URL`, `GITHUB_WEBHOOK_SECRET`) are loaded via environment variables.
