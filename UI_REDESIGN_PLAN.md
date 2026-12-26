# AegisOps AI — Frontend UI/UX Redesign Plan

## 1. Current State Inspection
- **Framework:** React 18, TypeScript, Vite, Tailwind CSS, TanStack Query, Axios, Recharts, Lucide React.
- **Existing Shell:** `DashboardPage.tsx` with `Sidebar.tsx` and `Navbar.tsx` switching tabs in-memory.
- **Gaps Identified:**
  1. Sidebar had 13 flat items without grouping, collapse toggle, or mobile drawer.
  2. Navbar lacked environment filter, global search, unread notification counter, and theme toggle.
  3. Overview didn't immediately surface active incidents with a 1-click "View Investigation →" action.
  4. AI Investigation & Recovery lacked dedicated beginner-friendly explanations and confirmation dialogs for high-impact actions.
  5. Settings/Workspace configuration was minimal (`account` + `roadmap`).

## 2. Design System (`frontend/src/components/ui/`)
- `PageHeader.tsx`: Consistent title, plain-English "What this page does" helper subtitle, and action slot.
- `EmptyState.tsx`: Clean icon, explanation, and optional next-step guidance.
- `ConfirmDialog.tsx`: Accessible confirmation modal for destructive/high-impact actions (e.g., Approve/Execute Recovery).
- `SkeletonCard.tsx`: Subtle loading placeholders.

## 3. Navigation Architecture (11 Core Views)
1. **Overview** — 5-second health summary, active incident callout, CPU/RAM, recent deployments, quick actions.
2. **Applications** — Projects & registered applications with live health checks.
3. **Monitoring** — Infrastructure Overview, Docker Containers, and Alert Rules/History.
4. **Incidents** — Filterable incident lifecycle, timeline, notes, and evidence.
5. **AI Investigation** — Dedicated Ollama RCA view separating verified evidence from AI hypotheses & uncertainty.
6. **Recovery** — Allowlisted self-healing requests, dry-run, human approval dialog, and audit trail.
7. **Deployments** — CI/CD history, commit SHA, and health verification status.
8. **Security** — Trivy vulnerability scans & CVE severity breakdown.
9. **Kubernetes** — Cluster pod readiness, restarts, and namespace events.
10. **Notifications** — Unread/read feed with mark-as-read actions.
11. **Settings** — Profile, RBAC role, workspace environment, API docs link, and Phase roadmap.
