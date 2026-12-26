import { apiClient } from "./client";
import type {
  AIAlertTuningResponse,
  AIAnalysis,
  AICapacityAdvisorResponse,
  AICopilotResponse,
  AIDeploymentRiskResponse,
  AILogSummaryResponse,
  AIPostmortemResponse,
  AIReliabilityBriefResponse,
  AIRunbookResponse,
  AISecurityTriageResponse,
  AlertItem,
  AlertRule,
  Application,
  AutomationControl,
  AutomationExecution,
  AutomationOverview,
  AutomationRule,
  CostEstimate,
  DashboardOverview,
  Deployment,
  DockerMonitoringResponse,
  HealthResponse,
  Incident,
  IncidentDetail,
  K8sEventsResponse,
  K8sGenerateRequest,
  K8sGenerateResponse,
  K8sPodsResponse,
  MetricSnapshot,
  MonitoringOverview,
  NotificationItem,
  Project,
  RecoveryActionCatalogItem,
  RecoveryExecution,
  RecoveryRequest,
  ReliabilityReport,
  ReportsOverview,
  ResourceIntelligence,
  ScheduledJob,
  SecurityScan,
  TokenResponse,
  User,
  Vulnerability,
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
  generateK8s: async (
    projectId: string,
    payload: K8sGenerateRequest
  ): Promise<K8sGenerateResponse> => {
    const { data } = await apiClient.post<K8sGenerateResponse>(
      `/projects/${projectId}/generate-k8s`,
      payload
    );
    return data;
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

export const incidentsApi = {
  list: async (params?: { status_filter?: string; severity?: string }): Promise<Incident[]> => {
    const { data } = await apiClient.get<Incident[]>("/incidents", { params });
    return data;
  },
  get: async (incidentId: string): Promise<IncidentDetail> => {
    const { data } = await apiClient.get<IncidentDetail>(`/incidents/${incidentId}`);
    return data;
  },
  create: async (payload: {
    project_id: string;
    application_id?: string;
    title: string;
    description?: string;
    severity: string;
  }): Promise<IncidentDetail> => {
    const { data } = await apiClient.post<IncidentDetail>("/incidents", payload);
    return data;
  },
  updateStatus: async (incidentId: string, status: string, note?: string): Promise<IncidentDetail> => {
    const { data } = await apiClient.patch<IncidentDetail>(`/incidents/${incidentId}/status`, {
      status,
      note,
    });
    return data;
  },
  investigate: async (incidentId: string): Promise<IncidentDetail> => {
    const { data } = await apiClient.post<IncidentDetail>(`/incidents/${incidentId}/investigate`);
    return data;
  },
  addNote: async (incidentId: string, message: string): Promise<void> => {
    await apiClient.post(`/incidents/${incidentId}/notes`, { message });
  },
};

export const aiApi = {
  analyzeIncident: async (incidentId: string): Promise<AIAnalysis> => {
    const { data } = await apiClient.post<AIAnalysis>("/ai/analyze-incident", {
      incident_id: incidentId,
    });
    return data;
  },
  listForIncident: async (incidentId: string): Promise<AIAnalysis[]> => {
    const { data } = await apiClient.get<AIAnalysis[]>(`/ai/incidents/${incidentId}/analyses`);
    return data;
  },
  copilot: async (payload: {
    question: string;
    project_id?: string;
    incident_id?: string;
  }): Promise<AICopilotResponse> => {
    const { data } = await apiClient.post<AICopilotResponse>("/ai/copilot", payload);
    return data;
  },
  postmortem: async (incidentId: string): Promise<AIPostmortemResponse> => {
    const { data } = await apiClient.post<AIPostmortemResponse>("/ai/postmortem", {
      incident_id: incidentId,
    });
    return data;
  },
  logSummary: async (payload: {
    project_id: string;
    incident_id?: string;
    query?: string;
    limit?: number;
  }): Promise<AILogSummaryResponse> => {
    const { data } = await apiClient.post<AILogSummaryResponse>("/ai/log-summary", payload);
    return data;
  },
  securityTriage: async (payload: {
    project_id: string;
    scan_id?: string;
  }): Promise<AISecurityTriageResponse> => {
    const { data } = await apiClient.post<AISecurityTriageResponse>("/ai/security-triage", payload);
    return data;
  },
  runbook: async (payload: {
    project_id: string;
    incident_id?: string;
    scenario?: string;
  }): Promise<AIRunbookResponse> => {
    const { data } = await apiClient.post<AIRunbookResponse>("/ai/runbook", payload);
    return data;
  },
  deploymentRisk: async (payload: {
    project_id: string;
    deployment_id?: string;
  }): Promise<AIDeploymentRiskResponse> => {
    const { data } = await apiClient.post<AIDeploymentRiskResponse>("/ai/deployment-risk", payload);
    return data;
  },
  capacityAdvisor: async (payload: {
    project_id: string;
    window_hours?: number;
  }): Promise<AICapacityAdvisorResponse> => {
    const { data } = await apiClient.post<AICapacityAdvisorResponse>("/ai/capacity-advisor", payload);
    return data;
  },
  alertTuning: async (payload: { project_id: string }): Promise<AIAlertTuningResponse> => {
    const { data } = await apiClient.post<AIAlertTuningResponse>("/ai/alert-tuning", payload);
    return data;
  },
  reliabilityBrief: async (payload: {
    project_id: string;
    window_hours?: number;
  }): Promise<AIReliabilityBriefResponse> => {
    const { data } = await apiClient.post<AIReliabilityBriefResponse>("/ai/reliability-brief", payload);
    return data;
  },
};

export const recoveryApi = {
  actions: async (): Promise<{
    emergency_disabled: boolean;
    actions: RecoveryActionCatalogItem[];
  }> => {
    const { data } = await apiClient.get("/recovery/actions");
    return data;
  },
  requests: async (): Promise<RecoveryRequest[]> => {
    const { data } = await apiClient.get<RecoveryRequest[]>("/recovery/requests");
    return data;
  },
  createRequest: async (payload: {
    project_id: string;
    incident_id?: string;
    application_id?: string;
    action_type: string;
    target_resource: string;
    dry_run: boolean;
  }): Promise<RecoveryRequest> => {
    const { data } = await apiClient.post<RecoveryRequest>("/recovery/requests", payload);
    return data;
  },
  approve: async (requestId: string): Promise<RecoveryRequest> => {
    const { data } = await apiClient.post<RecoveryRequest>(`/recovery/requests/${requestId}/approve`);
    return data;
  },
  reject: async (requestId: string): Promise<RecoveryRequest> => {
    const { data } = await apiClient.post<RecoveryRequest>(`/recovery/requests/${requestId}/reject`);
    return data;
  },
  execute: async (requestId: string): Promise<RecoveryExecution> => {
    const { data } = await apiClient.post<RecoveryExecution>(`/recovery/requests/${requestId}/execute`);
    return data;
  },
  toggleEmergencyStop: async (disabled: boolean): Promise<{ emergency_disabled: boolean }> => {
    const { data } = await apiClient.post("/recovery/emergency-stop", { disabled });
    return data;
  },
};

export const deploymentsApi = {
  list: async (): Promise<Deployment[]> => {
    const { data } = await apiClient.get<Deployment[]>("/deployments");
    return data;
  },
  create: async (payload: {
    project_id: string;
    application_id?: string;
    repository: string;
    branch: string;
    commit_sha: string;
    image_tag: string;
    environment: string;
    build_status: string;
    deployment_status: string;
  }): Promise<Deployment> => {
    const { data } = await apiClient.post<Deployment>("/deployments", payload);
    return data;
  },
};

export const securityApi = {
  scans: async (): Promise<SecurityScan[]> => {
    const { data } = await apiClient.get<SecurityScan[]>("/security/scans");
    return data;
  },
  runScan: async (payload: {
    project_id: string;
    target: string;
    scan_type: string;
  }): Promise<SecurityScan> => {
    const { data } = await apiClient.post<SecurityScan>("/security/scans", payload);
    return data;
  },
  vulnerabilities: async (severity?: string): Promise<Vulnerability[]> => {
    const { data } = await apiClient.get<Vulnerability[]>("/security/vulnerabilities", {
      params: severity ? { severity } : undefined,
    });
    return data;
  },
};

export const analyticsApi = {
  resources: async (windowHours = 24): Promise<ResourceIntelligence> => {
    const { data } = await apiClient.get<ResourceIntelligence>("/analytics/resources", {
      params: { window_hours: windowHours },
    });
    return data;
  },
  costs: async (windowHours = 24): Promise<CostEstimate> => {
    const { data } = await apiClient.get<CostEstimate>("/analytics/costs", {
      params: { window_hours: windowHours },
    });
    return data;
  },
};

export const reportsApi = {
  overview: async (): Promise<ReportsOverview> => {
    const { data } = await apiClient.get<ReportsOverview>("/reports/overview");
    return data;
  },
  reliability: async (): Promise<ReliabilityReport> => {
    const { data } = await apiClient.get<ReliabilityReport>("/reports/reliability");
    return data;
  },
};

export const notificationsApi = {
  list: async (unreadOnly = false): Promise<NotificationItem[]> => {
    const { data } = await apiClient.get<NotificationItem[]>("/notifications", {
      params: unreadOnly ? { unread_only: true } : undefined,
    });
    return data;
  },
  markRead: async (id: string): Promise<NotificationItem> => {
    const { data } = await apiClient.patch<NotificationItem>(`/notifications/${id}/read`);
    return data;
  },
  markAllRead: async (): Promise<{ marked_read: number }> => {
    const { data } = await apiClient.post("/notifications/read-all");
    return data;
  },
};

export const k8sApi = {
  pods: async (namespace?: string): Promise<K8sPodsResponse> => {
    const { data } = await apiClient.get<K8sPodsResponse>("/k8s/pods", {
      params: namespace ? { namespace } : undefined,
    });
    return data;
  },
  events: async (namespace?: string): Promise<K8sEventsResponse> => {
    const { data } = await apiClient.get<K8sEventsResponse>("/k8s/events", {
      params: namespace ? { namespace } : undefined,
    });
    return data;
  },
};

export const automationApi = {
  overview: async (): Promise<AutomationOverview> => {
    const { data } = await apiClient.get<AutomationOverview>("/automation/overview");
    return data;
  },
  listRules: async (): Promise<AutomationRule[]> => {
    const { data } = await apiClient.get<AutomationRule[]>("/automation/rules");
    return data;
  },
  createRule: async (payload: {
    name: string;
    description?: string;
    trigger_event: string;
    actions: string[];
    risk_level: "low" | "medium" | "high";
    approval_policy: string;
    cooldown_seconds: number;
  }): Promise<AutomationRule> => {
    const { data } = await apiClient.post<AutomationRule>("/automation/rules", payload);
    return data;
  },
  toggleRule: async (id: string): Promise<AutomationRule> => {
    const { data } = await apiClient.post<AutomationRule>(`/automation/rules/${id}/toggle`);
    return data;
  },
  pauseRule: async (id: string): Promise<AutomationRule> => {
    const { data } = await apiClient.post<AutomationRule>(`/automation/rules/${id}/pause`);
    return data;
  },
  testRule: async (id: string, dryRun = true): Promise<AutomationExecution[]> => {
    const { data } = await apiClient.post<AutomationExecution[]>(`/automation/rules/${id}/test`, {
      dry_run: dryRun,
      payload: {},
    });
    return data;
  },
  deleteRule: async (id: string): Promise<void> => {
    await apiClient.delete(`/automation/rules/${id}`);
  },
  listExecutions: async (status?: string): Promise<AutomationExecution[]> => {
    const { data } = await apiClient.get<AutomationExecution[]>("/automation/executions", {
      params: status ? { status } : undefined,
    });
    return data;
  },
  listJobs: async (): Promise<ScheduledJob[]> => {
    const { data } = await apiClient.get<ScheduledJob[]>("/automation/jobs");
    return data;
  },
  runJob: async (id: string): Promise<ScheduledJob> => {
    const { data } = await apiClient.post<ScheduledJob>(`/automation/jobs/${id}/run`);
    return data;
  },
  toggleJob: async (id: string): Promise<ScheduledJob> => {
    const { data } = await apiClient.post<ScheduledJob>(`/automation/jobs/${id}/toggle`);
    return data;
  },
  setEmergencyStop: async (enabled: boolean): Promise<AutomationControl> => {
    const { data } = await apiClient.post<AutomationControl>(
      "/automation/control/emergency-stop",
      null,
      { params: { enabled } }
    );
    return data;
  },
  setGlobalPause: async (paused: boolean): Promise<AutomationControl> => {
    const { data } = await apiClient.post<AutomationControl>(
      "/automation/control/pause",
      null,
      { params: { paused } }
    );
    return data;
  },
};
