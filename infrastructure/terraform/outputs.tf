output "namespace_name" {
  value       = kubernetes_namespace.aegisops.metadata[0].name
  description = "Provisioned AegisOps Kubernetes namespace."
}
