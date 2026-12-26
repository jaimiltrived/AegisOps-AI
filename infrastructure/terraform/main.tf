terraform {
  required_version = ">= 1.6.0"
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.30"
    }
  }
}

provider "kubernetes" {
  config_path = var.kubeconfig_path
}

resource "kubernetes_namespace" "aegisops" {
  metadata {
    name = var.namespace
    labels = {
      app         = "aegisops-ai"
      environment = var.environment
    }
  }
}

resource "kubernetes_secret" "aegisops_db" {
  metadata {
    name      = "aegisops-terraform-secrets"
    namespace = kubernetes_namespace.aegisops.metadata[0].name
  }

  data = {
    POSTGRES_USER     = var.postgres_user
    POSTGRES_PASSWORD = var.postgres_password
    JWT_SECRET_KEY    = var.jwt_secret_key
  }
}
