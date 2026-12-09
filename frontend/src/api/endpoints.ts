import { apiClient } from "./client";
import type {
  AlertItem,
  AlertRule,
  Application,
  DashboardOverview,
  DockerMonitoringResponse,
  HealthResponse,
  MetricSnapshot,
  MonitoringOverview,
  Project,
  TokenResponse,
  User,
} from "../types";

export const authApi = {
  register: async (payload: {
    email: string;
    username: string;
    full_name: string;
    password: string;
  }): Promise<TokenResponse> => {
    const { data } = await apiClient.post<TokenResponse>("/auth/register", payload);
    return data;
  },

  login: async (payload: { email: string; password: string }): Promise<TokenResponse> => {
    const { data } = await apiClient.post<TokenResponse>("/auth/login", payload);
    return data;
  },

  logout: async (refreshToken: string): Promise<void> => {
    await apiClient.post("/auth/logout", { refresh_token: refreshToken });
  },

  me: async (): Promise<User> => {
    const { data } = await apiClient.get<User>("/auth/me");
    return data;
  },
};

export const systemApi = {
  health: async (): Promise<HealthResponse> => {
    const { data } = await apiClient.get<HealthResponse>("/health");
    return data;
  },

  dashboardOverview: async (): Promise<DashboardOverview> => {
    const { data } = await apiClient.get<DashboardOverview>("/dashboard/overview");
    return data;
  },
};

export const projectsApi = {
  list: async (): Promise<Project[]> => {
    const { data } = await apiClient.get<Project[]>("/projects");
    return data;
  },
  create: async (payload: { name: string; description?: string }): Promise<Project> => {
    const { data } = await apiClient.post<Project>("/projects", payload);
    return data;
  },
  remove: async (projectId: string): Promise<void> => {
    await apiClient.delete(`/projects/${projectId}`);
  },
};

export const applicationsApi = {
  list: async (projectId?: string): Promise<Application[]> => {
    const { data } = await apiClient.get<Application[]>("/applications", {
      params: projectId ? { project_id: projectId } : undefined,
    });
    return data;
  },
  create: async (payload: {
    project_id: string;
    name: string;
    description?: string;
    environment: "production" | "staging" | "development";
    health_check_url?: string;
    monitoring_interval_seconds?: number;
  }): Promise<Application> => {
    const { data } = await apiClient.post<Application>("/applications", payload);
    return data;
  },
  remove: async (applicationId: string): Promise<void> => {
    await apiClient.delete(`/applications/${applicationId}`);
  },
  checkNow: async (applicationId: string): Promise<Application> => {
    const { data } = await apiClient.post<Application>(`/applications/${applicationId}/check`);
    return data;
  },
};

export const monitoringApi = {
  overview: async (): Promise<MonitoringOverview> => {
    const { data } = await apiClient.get<MonitoringOverview>("/monitoring/overview");
    return data;
  },
  containers: async (): Promise<DockerMonitoringResponse> => {
    const { data } = await apiClient.get<DockerMonitoringResponse>("/monitoring/containers");
    return data;
  },
  metrics: async (metricName?: string): Promise<MetricSnapshot[]> => {
    const { data } = await apiClient.get<MetricSnapshot[]>("/monitoring/metrics", {
      params: metricName ? { metric_name: metricName } : undefined,
    });
    return data;
  },
  rules: async (): Promise<AlertRule[]> => {
    const { data } = await apiClient.get<AlertRule[]>("/monitoring/rules");
    return data;
  },
  createRule: async (payload: {
    name: string;
    metric_type: string;
    operator: string;
    threshold: number;
    severity: string;
  }): Promise<AlertRule> => {
    const { data } = await apiClient.post<AlertRule>("/monitoring/rules", payload);
    return data;
  },
  alerts: async (): Promise<AlertItem[]> => {
    const { data } = await apiClient.get<AlertItem[]>("/monitoring/alerts");
    return data;
  },
};
