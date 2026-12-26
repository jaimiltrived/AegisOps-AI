variable "kubeconfig_path" {
  type        = string
  default     = "~/.kube/config"
  description = "Path to kubeconfig for target cluster."
}

variable "namespace" {
  type        = string
  default     = "aegisops"
  description = "Kubernetes namespace for AegisOps AI."
}

variable "environment" {
  type        = string
  default     = "staging"
  description = "Target deployment environment."
}

variable "postgres_user" {
  type    = string
  default = "aegisops"
}

variable "postgres_password" {
  type      = string
  sensitive = true
}

variable "jwt_secret_key" {
  type      = string
  sensitive = true
}
