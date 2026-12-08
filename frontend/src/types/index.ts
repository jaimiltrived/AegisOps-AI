export type UserRole =
  | "Administrator"
  | "Project Owner"
  | "DevOps Engineer"
  | "Developer"
  | "Viewer";

export interface User {
  id: string;
  email: string;
  username: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  environment: string;
  database: string;
  timestamp: string;
}

export interface MetricPoint {
  timestamp: string;
  cpu_percent: number;
  memory_percent: number;
  requests_per_min: number;
}

export interface DemoServicePreview {
  name: string;
  environment: string;
  status: string;
  uptime_percent: number;
  is_demo: boolean;
}

export interface DashboardOverview {
  phase: string;
  backend_status: string;
  database_status: string;
  authenticated_user_count: number;
  recent_audit_events: number;
  demo_mode: boolean;
  demo_notice: string;
  demo_metrics_series: MetricPoint[];
  demo_services: DemoServicePreview[];
  generated_at: string;
}

export interface Project {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  owner_id: string;
  is_archived: boolean;
  created_at: string;
  updated_at: string;
}

export interface Application {
  id: string;
  project_id: string;
  name: string;
  description: string | null;
  environment: "production" | "staging" | "development";
  health_check_url: string | null;
  monitoring_interval_seconds: number;
  status: string;
  last_checked_at: string | null;
  last_response_time_ms: number | null;
  last_http_status: number | null;
  created_at: string;
  updated_at: string;
}

export interface ContainerMetricItem {
  container_id: string;
  name: string;
  image: string;
  status: string;
  health: string;
  cpu_percent: number | null;
  memory_usage_mb: number | null;
  memory_limit_mb: number | null;
  memory_percent: number | null;
  restart_count: number;
}

export interface DockerMonitoringResponse {
  available: boolean;
  error: string | null;
  collected_at: string;
  containers: ContainerMetricItem[];
}

export interface MonitoringOverview {
  total_projects: number;
  total_applications: number;
  healthy_applications: number;
  unhealthy_applications: number;
  unknown_applications: number;
  active_alerts: number;
  docker_available: boolean;
  docker_error: string | null;
  container_count: number | null;
  prometheus_available: boolean;
  prometheus_error: string | null;
  cpu_usage_percent: number | null;
  memory_usage_percent: number | null;
  collected_at: string;
}

export interface MetricSnapshot {
  id: string;
  application_id: string | null;
  source: string;
  target_name: string;
  metric_name: string;
  metric_value: number;
  unit: string;
  recorded_at: string;
}

export interface AlertRule {
  id: string;
  project_id: string | null;
  name: string;
  metric_type: string;
  operator: string;
  threshold: number;
  severity: string;
  enabled: boolean;
  created_at: string;
}

export interface AlertItem {
  id: string;
  rule_id: string | null;
  project_id: string | null;
  application_id: string | null;
  title: string;
  severity: string;
  status: string;
  source: string;
  evidence: string | null;
  triggered_at: string;
  resolved_at: string | null;
}
