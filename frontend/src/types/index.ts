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

export interface AICopilotResponse {
  status: string;
  model_name: string;
  answer: string | null;
  cited_records: string[];
  confidence: number | null;
  limitations: string | null;
  error_message: string | null;
}

export interface AIPostmortemResponse {
  status: string;
  model_name: string;
  incident_id: string;
  title: string | null;
  executive_summary: string | null;
  root_cause: string | null;
  timeline_summary: string[];
  recovery_actions_taken: string[];
  action_items: string[];
  markdown_report: string | null;
  error_message: string | null;
}

export interface AILogSummaryResponse {
  status: string;
  model_name: string;
  total_entries_analyzed: number;
  summary: string | null;
  anomalies: string[];
  affected_components: string[];
  recommended_checks: string[];
  error_message: string | null;
}

export interface AISecurityPriorityItem {
  vulnerability_id: string;
  package_name: string;
  severity: string;
  recommendation: string;
}

export interface AISecurityTriageResponse {
  status: string;
  model_name: string;
  scan_id: string | null;
  risk_summary: string | null;
  priority_items: AISecurityPriorityItem[];
  limitations: string | null;
  error_message: string | null;
}

export interface AIRunbookResponse {
  status: string;
  model_name: string;
  title: string | null;
  prechecks: string[];
  steps: string[];
  verification_checks: string[];
  rollback_steps: string[];
  safety_warnings: string | null;
  error_message: string | null;
}

export interface AIDeploymentRiskResponse {
  status: string;
  model_name: string;
  risk_score: number | null;
  risk_level: string | null;
  summary: string | null;
  risk_factors: string[];
  pre_deploy_checks: string[];
  rollback_readiness: string | null;
  error_message: string | null;
}

export interface AICapacityAdvisorResponse {
  status: string;
  model_name: string;
  summary: string | null;
  rightsizing_recommendations: string[];
  estimated_monthly_savings_note: string | null;
  limitations: string | null;
  error_message: string | null;
}

export interface AIAlertTuningResponse {
  status: string;
  model_name: string;
  summary: string | null;
  noisy_rules: string[];
  tuning_recommendations: string[];
  error_message: string | null;
}

export interface AIReliabilityBriefResponse {
  status: string;
  model_name: string;
  headline: string | null;
  slo_status: string | null;
  key_wins: string[];
  top_risks: string[];
  priorities: string[];
  error_message: string | null;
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

export interface AICopilotResponse {
  status: string;
  model_name: string;
  answer: string | null;
  cited_records: string[];
  confidence: number | null;
  limitations: string | null;
  error_message: string | null;
}

export interface AIPostmortemResponse {
  status: string;
  model_name: string;
  incident_id: string;
  title: string | null;
  executive_summary: string | null;
  root_cause: string | null;
  timeline_summary: string[];
  recovery_actions_taken: string[];
  action_items: string[];
  markdown_report: string | null;
  error_message: string | null;
}

export interface AILogSummaryResponse {
  status: string;
  model_name: string;
  total_entries_analyzed: number;
  summary: string | null;
  anomalies: string[];
  affected_components: string[];
  recommended_checks: string[];
  error_message: string | null;
}

export interface AISecurityPriorityItem {
  vulnerability_id: string;
  package_name: string;
  severity: string;
  recommendation: string;
}

export interface AISecurityTriageResponse {
  status: string;
  model_name: string;
  scan_id: string | null;
  risk_summary: string | null;
  priority_items: AISecurityPriorityItem[];
  limitations: string | null;
  error_message: string | null;
}

export interface AIRunbookResponse {
  status: string;
  model_name: string;
  title: string | null;
  prechecks: string[];
  steps: string[];
  verification_checks: string[];
  rollback_steps: string[];
  safety_warnings: string | null;
  error_message: string | null;
}

export interface AIDeploymentRiskResponse {
  status: string;
  model_name: string;
  risk_score: number | null;
  risk_level: string | null;
  summary: string | null;
  risk_factors: string[];
  pre_deploy_checks: string[];
  rollback_readiness: string | null;
  error_message: string | null;
}

export interface AICapacityAdvisorResponse {
  status: string;
  model_name: string;
  summary: string | null;
  rightsizing_recommendations: string[];
  estimated_monthly_savings_note: string | null;
  limitations: string | null;
  error_message: string | null;
}

export interface AIAlertTuningResponse {
  status: string;
  model_name: string;
  summary: string | null;
  noisy_rules: string[];
  tuning_recommendations: string[];
  error_message: string | null;
}

export interface AIReliabilityBriefResponse {
  status: string;
  model_name: string;
  headline: string | null;
  slo_status: string | null;
  key_wins: string[];
  top_risks: string[];
  priorities: string[];
  error_message: string | null;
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

export interface IncidentEvent {
  id: string;
  incident_id: string;
  actor_id: string | null;
  event_type: string;
  message: string;
  metadata_json: string | null;
  created_at: string;
}

export interface IncidentEvidence {
  id: string;
  incident_id: string;
  evidence_type: string;
  source: string;
  summary: string;
  payload_json: string;
  collected_at: string;
}

export interface Incident {
  id: string;
  project_id: string;
  application_id: string | null;
  alert_id: string | null;
  title: string;
  description: string | null;
  severity: "Critical" | "High" | "Medium" | "Low";
  status: string;
  detection_source: string;
  root_cause_hypothesis: string | null;
  recovery_recommendation: string | null;
  first_detected_at: string;
  last_updated_at: string;
  resolved_at: string | null;
}

export interface IncidentDetail extends Incident {
  events: IncidentEvent[];
  evidence: IncidentEvidence[];
}

export interface AIHypothesis {
  cause: string;
  confidence: number;
  evidence_cited: string[];
  reasoning: string;
}

export interface AIRecommendedAction {
  action: string;
  risk_level: "Low" | "Medium" | "High";
  rationale: string;
}

export interface AIAnalysis {
  id: string;
  incident_id: string;
  provider: string;
  model_name: string;
  status: "completed" | "unavailable" | "invalid_output" | string;
  summary: string | null;
  hypotheses: AIHypothesis[];
  uncertainty_notes: string | null;
  recommended_actions: AIRecommendedAction[];
  error_message: string | null;
  created_at: string;
}

export interface RecoveryActionCatalogItem {
  action_type: string;
  title: string;
  description: string;
  impact_level: string;
  requires_approval: boolean;
}

export interface RecoveryExecution {
  id: string;
  request_id: string;
  status: string;
  output: string;
  verification_status: string | null;
  started_at: string;
  completed_at: string;
}

export interface RecoveryRequest {
  id: string;
  project_id: string;
  incident_id: string | null;
  application_id: string | null;
  action_type: string;
  target_resource: string;
  parameters_json: string;
  requested_by_id: string;
  approved_by_id: string | null;
  requires_approval: boolean;
  dry_run: boolean;
  approval_status: string;
  execution_status: string;
  created_at: string;
  approved_at: string | null;
  executed_at: string | null;
  executions: RecoveryExecution[];
}

export interface Deployment {
  id: string;
  project_id: string;
  application_id: string | null;
  repository: string;
  branch: string;
  commit_sha: string;
  image_tag: string;
  environment: string;
  build_status: string;
  deployment_status: string;
  health_verified: boolean;
  deployed_at: string;
  created_at: string;
}

export interface Vulnerability {
  id: string;
  scan_id: string;
  vulnerability_id: string;
  package_name: string;
  installed_version: string;
  fixed_version: string | null;
  severity: string;
  title: string | null;
  is_confirmed_exploitable: boolean;
}

export interface SecurityScan {
  id: string;
  project_id: string;
  application_id: string | null;
  target: string;
  scan_type: string;
  scanner: string;
  status: string;
  critical_count: number;
  high_count: number;
  medium_count: number;
  low_count: number;
  error_message: string | null;
  scanned_at: string;
  vulnerabilities: Vulnerability[];
}

export interface ResourceTrendPoint {
  recorded_at: string;
  target_name: string;
  value: number;
  unit: string;
}

export interface TargetResourceSummary {
  target_name: string;
  cpu_avg_percent: number | null;
  memory_avg_percent: number | null;
  storage_avg_percent: number | null;
  sample_count: number;
  classification: string;
  recommendation: string;
}

export interface ResourceIntelligence {
  window_hours: number;
  telemetry_available: boolean;
  cpu_avg_percent: number | null;
  memory_avg_percent: number | null;
  storage_avg_percent: number | null;
  total_snapshots: number;
  cpu_trends: ResourceTrendPoint[];
  memory_trends: ResourceTrendPoint[];
  storage_trends: ResourceTrendPoint[];
  targets: TargetResourceSummary[];
  notes: string;
}

export interface CostEstimate {
  is_estimate: boolean;
  billing_source: string;
  disclaimer: string;
  estimated_cpu_monthly_usd: number | null;
  estimated_memory_monthly_usd: number | null;
  estimated_storage_monthly_usd: number | null;
  estimated_total_monthly_usd: number | null;
  potential_monthly_savings_usd: number | null;
  recommendations: string[];
}

export interface ReliabilityFormulaDoc {
  metric: string;
  formula: string;
  missing_data_rule: string;
}

export interface ReliabilityReport {
  window_start: string;
  window_end: string;
  total_incidents: number;
  resolved_incidents: number;
  mttd_seconds: number | null;
  mttr_seconds: number | null;
  incident_frequency_per_day: number;
  total_deployments: number;
  successful_deployments: number;
  deployment_success_rate_percent: number | null;
  total_recovery_executions: number;
  successful_recovery_executions: number;
  recovery_success_rate_percent: number | null;
  recovery_effectiveness_percent: number | null;
  formulas: ReliabilityFormulaDoc[];
}

export interface ReportsOverview {
  total_projects: number;
  total_applications: number;
  total_incidents: number;
  open_incidents: number;
  total_deployments: number;
  total_security_scans: number;
  reliability: ReliabilityReport;
}

export interface NotificationItem {
  id: string;
  user_id: string;
  category: string;
  severity: string;
  title: string;
  message: string;
  resource_type: string | null;
  resource_id: string | null;
  is_read: boolean;
  created_at: string;
  read_at: string | null;
}

export interface K8sPodItem {
  name: string;
  namespace: string;
  phase: string;
  ready: boolean;
  restart_count: number;
  node_name: string | null;
}

export interface K8sPodsResponse {
  available: boolean;
  namespace: string;
  error: string | null;
  collected_at: string;
  pods: K8sPodItem[];
}

export interface K8sEventItem {
  name: string;
  namespace: string;
  type: string;
  reason: string;
  message: string;
  involved_object: string;
  last_timestamp: string | null;
}

export interface K8sEventsResponse {
  available: boolean;
  namespace: string;
  error: string | null;
  collected_at: string;
  events: K8sEventItem[];
}

export interface K8sGenerateRequest {
  application_id?: string | null;
  namespace: string;
  image: string;
  replicas: number;
  port: number;
  enable_ingress: boolean;
  ingress_host: string;
  cpu_request?: string;
  memory_request?: string;
  cpu_limit?: string;
  memory_limit?: string;
}

export interface K8sManifestItem {
  filename: string;
  kind: string;
  content: string;
}

export interface K8sGenerateResponse {
  project_id: string;
  project_name: string;
  namespace: string;
  manifests: K8sManifestItem[];
  combined_yaml: string;
}

export interface AutomationControl {
  id: string;
  emergency_stop: boolean;
  global_paused: boolean;
  updated_by_id: string | null;
  updated_at: string;
}

export interface AutomationOverview {
  control: AutomationControl;
  total_rules: number;
  active_rules: number;
  paused_rules: number;
  total_executions: number;
  completed_executions: number;
  waiting_approval_executions: number;
  failed_executions: number;
  skipped_executions: number;
  scheduled_jobs_count: number;
  enabled_jobs_count: number;
}

export interface AutomationRule {
  id: string;
  project_id: string | null;
  created_by_id: string | null;
  name: string;
  description: string | null;
  enabled: boolean;
  paused: boolean;
  trigger_event: string;
  conditions_json: string;
  actions_json: string;
  risk_level: string;
  approval_policy: string;
  cooldown_seconds: number;
  timeout_seconds: number;
  max_retries: number;
  last_triggered_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface AICopilotResponse {
  status: string;
  model_name: string;
  answer: string | null;
  cited_records: string[];
  confidence: number | null;
  limitations: string | null;
  error_message: string | null;
}

export interface AIPostmortemResponse {
  status: string;
  model_name: string;
  incident_id: string;
  title: string | null;
  executive_summary: string | null;
  root_cause: string | null;
  timeline_summary: string[];
  recovery_actions_taken: string[];
  action_items: string[];
  markdown_report: string | null;
  error_message: string | null;
}

export interface AILogSummaryResponse {
  status: string;
  model_name: string;
  total_entries_analyzed: number;
  summary: string | null;
  anomalies: string[];
  affected_components: string[];
  recommended_checks: string[];
  error_message: string | null;
}

export interface AISecurityPriorityItem {
  vulnerability_id: string;
  package_name: string;
  severity: string;
  recommendation: string;
}

export interface AISecurityTriageResponse {
  status: string;
  model_name: string;
  scan_id: string | null;
  risk_summary: string | null;
  priority_items: AISecurityPriorityItem[];
  limitations: string | null;
  error_message: string | null;
}

export interface AIRunbookResponse {
  status: string;
  model_name: string;
  title: string | null;
  prechecks: string[];
  steps: string[];
  verification_checks: string[];
  rollback_steps: string[];
  safety_warnings: string | null;
  error_message: string | null;
}

export interface AIDeploymentRiskResponse {
  status: string;
  model_name: string;
  risk_score: number | null;
  risk_level: string | null;
  summary: string | null;
  risk_factors: string[];
  pre_deploy_checks: string[];
  rollback_readiness: string | null;
  error_message: string | null;
}

export interface AICapacityAdvisorResponse {
  status: string;
  model_name: string;
  summary: string | null;
  rightsizing_recommendations: string[];
  estimated_monthly_savings_note: string | null;
  limitations: string | null;
  error_message: string | null;
}

export interface AIAlertTuningResponse {
  status: string;
  model_name: string;
  summary: string | null;
  noisy_rules: string[];
  tuning_recommendations: string[];
  error_message: string | null;
}

export interface AIReliabilityBriefResponse {
  status: string;
  model_name: string;
  headline: string | null;
  slo_status: string | null;
  key_wins: string[];
  top_risks: string[];
  priorities: string[];
  error_message: string | null;
}

export interface AutomationExecution {
  id: string;
  rule_id: string;
  event_id: string | null;
  project_id: string | null;
  status: string;
  dry_run: boolean;
  trigger_reason: string;
  steps_json: string;
  error_message: string | null;
  retry_count: number;
  started_at: string;
  finished_at: string | null;
}

export interface ScheduledJob {
  id: string;
  project_id: string | null;
  name: string;
  job_type: string;
  interval_seconds: number;
  enabled: boolean;
  is_running: boolean;
  last_run_at: string | null;
  next_run_at: string | null;
  last_status: string | null;
  last_error: string | null;
  created_at: string;
  updated_at: string;
}

export interface AICopilotResponse {
  status: string;
  model_name: string;
  answer: string | null;
  cited_records: string[];
  confidence: number | null;
  limitations: string | null;
  error_message: string | null;
}

export interface AIPostmortemResponse {
  status: string;
  model_name: string;
  incident_id: string;
  title: string | null;
  executive_summary: string | null;
  root_cause: string | null;
  timeline_summary: string[];
  recovery_actions_taken: string[];
  action_items: string[];
  markdown_report: string | null;
  error_message: string | null;
}

export interface AILogSummaryResponse {
  status: string;
  model_name: string;
  total_entries_analyzed: number;
  summary: string | null;
  anomalies: string[];
  affected_components: string[];
  recommended_checks: string[];
  error_message: string | null;
}

export interface AISecurityPriorityItem {
  vulnerability_id: string;
  package_name: string;
  severity: string;
  recommendation: string;
}

export interface AISecurityTriageResponse {
  status: string;
  model_name: string;
  scan_id: string | null;
  risk_summary: string | null;
  priority_items: AISecurityPriorityItem[];
  limitations: string | null;
  error_message: string | null;
}

export interface AIRunbookResponse {
  status: string;
  model_name: string;
  title: string | null;
  prechecks: string[];
  steps: string[];
  verification_checks: string[];
  rollback_steps: string[];
  safety_warnings: string | null;
  error_message: string | null;
}

export interface AIDeploymentRiskResponse {
  status: string;
  model_name: string;
  risk_score: number | null;
  risk_level: string | null;
  summary: string | null;
  risk_factors: string[];
  pre_deploy_checks: string[];
  rollback_readiness: string | null;
  error_message: string | null;
}

export interface AICapacityAdvisorResponse {
  status: string;
  model_name: string;
  summary: string | null;
  rightsizing_recommendations: string[];
  estimated_monthly_savings_note: string | null;
  limitations: string | null;
  error_message: string | null;
}

export interface AIAlertTuningResponse {
  status: string;
  model_name: string;
  summary: string | null;
  noisy_rules: string[];
  tuning_recommendations: string[];
  error_message: string | null;
}

export interface AIReliabilityBriefResponse {
  status: string;
  model_name: string;
  headline: string | null;
  slo_status: string | null;
  key_wins: string[];
  top_risks: string[];
  priorities: string[];
  error_message: string | null;
}
