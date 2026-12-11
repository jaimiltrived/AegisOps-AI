import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "../context/AuthContext";
import { LoginPage } from "../pages/LoginPage";
import { RegisterPage } from "../pages/RegisterPage";
import { StatusBadge } from "../components/StatusBadge";
import { OverviewPanel } from "../components/monitoring/OverviewPanel";
import { ContainersPanel } from "../components/monitoring/ContainersPanel";
import { monitoringApi } from "../api/endpoints";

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

    renderWithProviders(<OverviewPanel />);

    await waitFor(() => {
      expect(screen.getByText("2 / 3")).toBeInTheDocument();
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
});
