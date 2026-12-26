import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { ThemeProvider } from "../context/ThemeContext";
import { Navbar } from "../components/Navbar";
import { describe, expect, it, vi } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "../context/AuthContext";
import { LoginPage } from "../pages/LoginPage";
import { RegisterPage } from "../pages/RegisterPage";
import { StatusBadge } from "../components/StatusBadge";
import { OverviewPanel } from "../components/monitoring/OverviewPanel";
import { ContainersPanel } from "../components/monitoring/ContainersPanel";
import { IncidentsPanel } from "../components/monitoring/IncidentsPanel";
import { RecoveryPanel } from "../components/monitoring/RecoveryPanel";
import { ResourceIntelligencePanel } from "../components/monitoring/ResourceIntelligencePanel";
import { ReliabilityPanel } from "../components/monitoring/ReliabilityPanel";
import { NotificationsPanel } from "../components/monitoring/NotificationsPanel";
import { KubernetesPanel } from "../components/monitoring/KubernetesPanel";
import { AIInvestigationPanel } from "../components/monitoring/AIInvestigationPanel";
import { SettingsPanel } from "../components/monitoring/SettingsPanel";
import { ArchitectureTopology } from "../components/monitoring/ArchitectureTopology";
import { ModeSelector } from "../components/ModeSelector";
import { analyticsApi, applicationsApi, aiApi, deploymentsApi, incidentsApi, k8sApi, monitoringApi, notificationsApi, projectsApi, recoveryApi, reportsApi, securityApi, systemApi } from "../api/endpoints";

vi.mock("../api/endpoints", () => ({
  authApi: {
    me: vi.fn(),
    login: vi.fn(),
    register: vi.fn(),
    logout: vi.fn(),
  },
  systemApi: {
    health: vi.fn(),
    dashboardOverview: vi.fn(),
  },
  monitoringApi: {
    overview: vi.fn(),
    containers: vi.fn(),
    metrics: vi.fn(),
    rules: vi.fn(),
    alerts: vi.fn(),
  },
  projectsApi: {
    list: vi.fn(),
  },
  applicationsApi: {
    list: vi.fn(),
  },
  incidentsApi: {
    list: vi.fn(),
    get: vi.fn(),
  },
  aiApi: {
    analyzeIncident: vi.fn(),
    listForIncident: vi.fn(),
  },
  recoveryApi: {
    actions: vi.fn(),
    requests: vi.fn(),
  },
  analyticsApi: {
    resources: vi.fn(),
    costs: vi.fn(),
  },
  reportsApi: {
    overview: vi.fn(),
    reliability: vi.fn(),
  },
  notificationsApi: {
    list: vi.fn(),
    markRead: vi.fn(),
    markAllRead: vi.fn(),
  },
  k8sApi: {
    pods: vi.fn(),
    events: vi.fn(),
  },
  deploymentsApi: {
    list: vi.fn(),
  },
  securityApi: {
    scans: vi.fn(),
  },
}));

function renderWithProviders(ui: React.ReactElement) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter>{ui}</MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

describe("AegisOps AI Frontend Phase 1 & Phase 2", () => {
  it("renders LoginPage with email, password, and submit button", () => {
    renderWithProviders(<LoginPage />);
    expect(screen.getByText("AegisOps AI")).toBeInTheDocument();
    expect(screen.getByLabelText("Email Address")).toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign In" })).toBeInTheDocument();
  });

  it("renders RegisterPage with required fields", () => {
    renderWithProviders(<RegisterPage />);
    expect(screen.getByText("Create AegisOps Account")).toBeInTheDocument();
    expect(screen.getByLabelText("Full Name")).toBeInTheDocument();
    expect(screen.getByLabelText("Username")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Create Account" })).toBeInTheDocument();
  });

  it("renders StatusBadge with explicit LIVE DATA label", () => {
    render(<StatusBadge label="LIVE DATA" variant="live" />);
    expect(screen.getByText("LIVE DATA")).toBeInTheDocument();
  });

  it("OverviewPanel clearly distinguishes unavailable Prometheus/Docker from zero", async () => {
    vi.mocked(monitoringApi.overview).mockResolvedValue({
      total_projects: 2,
      total_applications: 3,
      healthy_applications: 2,
      unhealthy_applications: 1,
      unknown_applications: 0,
      active_alerts: 1,
      docker_available: false,
      docker_error: "Docker daemon unavailable",
      container_count: null,
      prometheus_available: false,
      prometheus_error: "Prometheus unreachable",
      cpu_usage_percent: null,
      memory_usage_percent: null,
      collected_at: new Date().toISOString(),
    });
    vi.mocked(monitoringApi.metrics).mockResolvedValue([]);
    vi.mocked(incidentsApi.list).mockResolvedValue([]);
    vi.mocked(deploymentsApi.list).mockResolvedValue([]);

    renderWithProviders(<OverviewPanel />);

    await waitFor(() => {
      expect(screen.getByText("Healthy: 2 • Down: 1")).toBeInTheDocument();
      expect(screen.getByText("2 PROJECTS")).toBeInTheDocument();
    });
    expect(screen.getAllByText("Unavailable").length).toBeGreaterThanOrEqual(2);
  });

  it("ContainersPanel displays Docker Daemon Unavailable notice when disconnected", async () => {
    vi.mocked(monitoringApi.containers).mockResolvedValue({
      available: false,
      error: "Cannot connect to Docker daemon",
      collected_at: new Date().toISOString(),
      containers: [],
    });

    renderWithProviders(<ContainersPanel />);

    await waitFor(() => {
      expect(screen.getByText("Docker Daemon Unavailable")).toBeInTheDocument();
    });
    expect(screen.getByText("Cannot connect to Docker daemon")).toBeInTheDocument();
  });

  it("IncidentsPanel renders incident list and timeline details", async () => {
    vi.mocked(projectsApi.list).mockResolvedValue([
      {
        id: "p1",
        name: "Core",
        slug: "core-1",
        description: null,
        owner_id: "u1",
        is_archived: false,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
    ]);
    vi.mocked(applicationsApi.list).mockResolvedValue([]);
    vi.mocked(incidentsApi.list).mockResolvedValue([
      {
        id: "inc-1",
        project_id: "p1",
        application_id: null,
        alert_id: null,
        title: "API 500 Spike",
        description: null,
        severity: "Critical",
        status: "Detected",
        detection_source: "manual",
        root_cause_hypothesis: null,
        recovery_recommendation: null,
        first_detected_at: new Date().toISOString(),
        last_updated_at: new Date().toISOString(),
        resolved_at: null,
      },
    ]);
    vi.mocked(incidentsApi.get).mockResolvedValue({
      id: "inc-1",
      project_id: "p1",
      application_id: null,
      alert_id: null,
      title: "API 500 Spike",
      description: null,
      severity: "Critical",
      status: "Detected",
      detection_source: "manual",
      root_cause_hypothesis: null,
      recovery_recommendation: null,
      first_detected_at: new Date().toISOString(),
      last_updated_at: new Date().toISOString(),
      resolved_at: null,
      events: [
        {
          id: "ev-1",
          incident_id: "inc-1",
          actor_id: "u1",
          event_type: "created",
          message: "Incident detected (Critical) via manual",
          metadata_json: null,
          created_at: new Date().toISOString(),
        },
      ],
      evidence: [],
    });
    vi.mocked(aiApi.listForIncident).mockResolvedValue([
      {
        id: "ai-1",
        incident_id: "inc-1",
        provider: "ollama",
        model_name: "llama3.2:3b",
        status: "completed",
        summary: "Database connection timeout detected in logs.",
        hypotheses: [
          {
            cause: "DB pool exhausted",
            confidence: 0.85,
            evidence_cited: ["timeout log"],
            reasoning: "Repeated pool timeout errors.",
          },
        ],
        uncertainty_notes: "Check database max_connections.",
        recommended_actions: [
          {
            action: "Inspect DB config",
            risk_level: "Low",
            rationale: "Safe read-only check.",
          },
        ],
        error_message: null,
        created_at: new Date().toISOString(),
      },
    ]);

    renderWithProviders(<IncidentsPanel />);

    await waitFor(() => {
      expect(screen.getAllByText("API 500 Spike").length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText("Incident detected (Critical) via manual")).toBeInTheDocument();
      expect(screen.getByText("DB pool exhausted")).toBeInTheDocument();
    });
  });

  it("RecoveryPanel renders allowlisted actions and approval controls", async () => {
    vi.mocked(projectsApi.list).mockResolvedValue([
      {
        id: "p1",
        name: "Core",
        slug: "core-1",
        description: null,
        owner_id: "u1",
        is_archived: false,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
    ]);
    vi.mocked(incidentsApi.list).mockResolvedValue([]);
    vi.mocked(recoveryApi.actions).mockResolvedValue({
      emergency_disabled: false,
      actions: [
        {
          action_type: "restart_docker_container",
          title: "Restart Docker Container",
          description: "Safe restart",
          impact_level: "High",
          requires_approval: true,
        },
      ],
    });
    vi.mocked(recoveryApi.requests).mockResolvedValue([
      {
        id: "rec-1",
        project_id: "p1",
        incident_id: null,
        application_id: null,
        action_type: "restart_docker_container",
        target_resource: "payment-api",
        parameters_json: "{}",
        requested_by_id: "u1",
        approved_by_id: null,
        requires_approval: true,
        dry_run: false,
        approval_status: "pending_approval",
        execution_status: "pending",
        created_at: new Date().toISOString(),
        approved_at: null,
        executed_at: null,
        executions: [],
      },
    ]);

    renderWithProviders(<RecoveryPanel />);

    await waitFor(() => {
      expect(screen.getByText("payment-api")).toBeInTheDocument();
      expect(screen.getByRole("button", { name: "Approve" })).toBeInTheDocument();
    });
  });

  it("ResourceIntelligencePanel and ReliabilityPanel render missing-data states cleanly", async () => {
    vi.mocked(analyticsApi.resources).mockResolvedValue({
      window_hours: 24,
      telemetry_available: false,
      cpu_avg_percent: null,
      memory_avg_percent: null,
      storage_avg_percent: null,
      total_snapshots: 0,
      cpu_trends: [],
      memory_trends: [],
      storage_trends: [],
      targets: [],
      notes: "No telemetry recorded.",
    });

    renderWithProviders(<ResourceIntelligencePanel />);
    await waitFor(() => {
      expect(screen.getAllByText("No Telemetry").length).toBe(3);
    });

    vi.mocked(reportsApi.overview).mockResolvedValue({
      total_projects: 1,
      total_applications: 1,
      total_incidents: 0,
      open_incidents: 0,
      total_deployments: 0,
      total_security_scans: 0,
      reliability: {
        window_start: new Date().toISOString(),
        window_end: new Date().toISOString(),
        total_incidents: 0,
        resolved_incidents: 0,
        mttd_seconds: null,
        mttr_seconds: null,
        incident_frequency_per_day: 0,
        total_deployments: 0,
        successful_deployments: 0,
        deployment_success_rate_percent: null,
        total_recovery_executions: 0,
        successful_recovery_executions: 0,
        recovery_success_rate_percent: null,
        recovery_effectiveness_percent: null,
        formulas: [],
      },
    });

    renderWithProviders(<ReliabilityPanel />);
    await waitFor(() => {
      expect(screen.getAllByText("No Data").length).toBe(4);
    });
  });

  it("NotificationsPanel and KubernetesPanel render live/unavailable states", async () => {
    vi.mocked(notificationsApi.list).mockResolvedValue([
      {
        id: "n1",
        user_id: "u1",
        category: "incident",
        severity: "Critical",
        title: "Incident Detected: High CPU",
        message: "Auto-detected",
        resource_type: "incident",
        resource_id: "inc-1",
        is_read: false,
        created_at: new Date().toISOString(),
        read_at: null,
      },
    ]);
    renderWithProviders(<NotificationsPanel />);
    await waitFor(() => {
      expect(screen.getByText("Incident Detected: High CPU")).toBeInTheDocument();
    });

    vi.mocked(k8sApi.pods).mockResolvedValue({
      available: false,
      namespace: "default",
      error: "No kubeconfig",
      collected_at: new Date().toISOString(),
      pods: [],
    });
    vi.mocked(k8sApi.events).mockResolvedValue({
      available: false,
      namespace: "default",
      error: "No kubeconfig",
      collected_at: new Date().toISOString(),
      events: [],
    });
    renderWithProviders(<KubernetesPanel />);
    await waitFor(() => {
      expect(screen.getByText("Kubernetes Cluster Unavailable")).toBeInTheDocument();
    });
  });

  it("AIInvestigationPanel and SettingsPanel render redesigned command center views", async () => {
    vi.mocked(incidentsApi.list).mockResolvedValue([]);
    renderWithProviders(<AIInvestigationPanel />);
    await waitFor(() => {
      expect(screen.getByText("AI SRE Intelligence")).toBeInTheDocument();
      expect(screen.getByText("SRE Copilot Q&A")).toBeInTheDocument();
      expect(screen.getByText("Runbook Generator")).toBeInTheDocument();
      expect(screen.getByText("No incident selected")).toBeInTheDocument();
    });

    renderWithProviders(
      <SettingsPanel
        user={{
          id: "u1",
          email: "sre@aegisops.dev",
          username: "sre_lead",
          full_name: "SRE Lead",
          role: "Administrator",
          is_active: true,
          created_at: new Date().toISOString(),
        }}
      />
    );
    expect(screen.getByText("Workspace & Account Settings")).toBeInTheDocument();
    expect(screen.getByText("SRE Lead")).toBeInTheDocument();
  });

  it("ModeSelector renders all 7 operating modes and ArchitectureTopology renders live service nodes", async () => {
    const onSelect = vi.fn();
    render(<ModeSelector activeMode="overview" onSelectMode={onSelect} />);
    expect(screen.getByRole("tab", { name: "Overview" })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByRole("tab", { name: "AI Intelligence" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Infrastructure" })).toBeInTheDocument();

    vi.mocked(systemApi.health).mockResolvedValue({
      status: "healthy",
      service: "AegisOps AI",
      version: "0.1.0",
      environment: "development",
      database: "healthy",
      timestamp: new Date().toISOString(),
    });
    vi.mocked(securityApi.scans).mockResolvedValue([]);
    renderWithProviders(<ArchitectureTopology />);
    await waitFor(() => {
      expect(screen.getByText("System Architecture & Service Topology")).toBeInTheDocument();
      expect(screen.getAllByText("FastAPI Control Plane").length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText("PostgreSQL Database")).toBeInTheDocument();
    });
  });

  it("Navbar renders classic Light/Dark/System theme selector and updates document theme", () => {
    render(
      <ThemeProvider>
        <Navbar
          user={{
            id: "u1",
            email: "sre@aegisops.dev",
            username: "sre_lead",
            full_name: "SRE Lead",
            role: "Administrator",
            is_active: true,
            created_at: new Date().toISOString(),
          }}
          environment="all"
          onChangeEnvironment={vi.fn()}
          searchQuery=""
          onSearchChange={vi.fn()}
          unreadNotifications={2}
          onOpenNotifications={vi.fn()}
          onOpenMobileMenu={vi.fn()}
          isRefreshing={false}
          onRefresh={vi.fn()}
          onLogout={vi.fn()}
        />
      </ThemeProvider>
    );

    const lightBtn = screen.getByRole("button", { name: "Light theme" });
    const darkBtn = screen.getByRole("button", { name: "Dark theme" });
    const systemBtn = screen.getByRole("button", { name: "System theme" });
    expect(lightBtn).toBeInTheDocument();
    expect(darkBtn).toBeInTheDocument();
    expect(systemBtn).toBeInTheDocument();

    fireEvent.click(lightBtn);
    expect(document.documentElement.classList.contains("dark")).toBe(false);
    fireEvent.click(darkBtn);
    expect(document.documentElement.classList.contains("dark")).toBe(true);
  });
});
