import re
from typing import List, Optional
from urllib.parse import urlparse

from app.models.monitoring import Application, Project
from app.schemas.projects import K8sGenerateRequest, K8sGenerateResponse, K8sManifestItem


def _k8s_label(value: str, fallback: str = "app") -> str:
    """Normalize an arbitrary name to a valid RFC-1123 Kubernetes resource name."""
    cleaned = re.sub(r"[^a-z0-9-]+", "-", value.lower()).strip("-")
    if not cleaned:
        cleaned = fallback
    return cleaned[:63].strip("-") or fallback


def _extract_health_path(health_check_url: Optional[str]) -> str:
    """Extract the URL path for Kubernetes HTTP probes, defaulting to /health."""
    if not health_check_url:
        return "/health"
    parsed = urlparse(health_check_url)
    path = parsed.path or "/health"
    return path if path.startswith("/") else f"/{path}"


def _build_namespace_yaml(namespace: str) -> str:
    return (
        "apiVersion: v1\n"
        "kind: Namespace\n"
        "metadata:\n"
        f"  name: {namespace}\n"
        "  labels:\n"
        "    app.kubernetes.io/managed-by: aegisops-ai\n"
    )


def _build_deployment_yaml(
    app_name: str,
    project_slug: str,
    environment: str,
    health_path: str,
    req: K8sGenerateRequest,
) -> str:
    return (
        "apiVersion: apps/v1\n"
        "kind: Deployment\n"
        "metadata:\n"
        f"  name: {app_name}\n"
        f"  namespace: {req.namespace}\n"
        "  labels:\n"
        f"    app.kubernetes.io/name: {app_name}\n"
        f"    app.kubernetes.io/part-of: {project_slug}\n"
        f"    environment: {environment}\n"
        "spec:\n"
        f"  replicas: {req.replicas}\n"
        "  selector:\n"
        "    matchLabels:\n"
        f"      app.kubernetes.io/name: {app_name}\n"
        "  template:\n"
        "    metadata:\n"
        "      labels:\n"
        f"        app.kubernetes.io/name: {app_name}\n"
        f"        app.kubernetes.io/part-of: {project_slug}\n"
        f"        environment: {environment}\n"
        "    spec:\n"
        "      securityContext:\n"
        "        runAsNonRoot: true\n"
        "        seccompProfile:\n"
        "          type: RuntimeDefault\n"
        "      containers:\n"
        f"        - name: {app_name}\n"
        f"          image: {req.image}\n"
        "          imagePullPolicy: IfNotPresent\n"
        "          ports:\n"
        f"            - containerPort: {req.port}\n"
        "          securityContext:\n"
        "            allowPrivilegeEscalation: false\n"
        "            capabilities:\n"
        "              drop: [\"ALL\"]\n"
        "          resources:\n"
        "            requests:\n"
        f"              cpu: \"{req.cpu_request}\"\n"
        f"              memory: \"{req.memory_request}\"\n"
        "            limits:\n"
        f"              cpu: \"{req.cpu_limit}\"\n"
        f"              memory: \"{req.memory_limit}\"\n"
        "          readinessProbe:\n"
        "            httpGet:\n"
        f"              path: {health_path}\n"
        f"              port: {req.port}\n"
        "            initialDelaySeconds: 5\n"
        "            periodSeconds: 10\n"
        "          livenessProbe:\n"
        "            httpGet:\n"
        f"              path: {health_path}\n"
        f"              port: {req.port}\n"
        "            initialDelaySeconds: 15\n"
        "            periodSeconds: 20\n"
    )


def _build_service_yaml(app_name: str, project_slug: str, req: K8sGenerateRequest) -> str:
    return (
        "apiVersion: v1\n"
        "kind: Service\n"
        "metadata:\n"
        f"  name: {app_name}\n"
        f"  namespace: {req.namespace}\n"
        "  labels:\n"
        f"    app.kubernetes.io/name: {app_name}\n"
        f"    app.kubernetes.io/part-of: {project_slug}\n"
        "spec:\n"
        "  type: ClusterIP\n"
        "  selector:\n"
        f"    app.kubernetes.io/name: {app_name}\n"
        "  ports:\n"
        "    - name: http\n"
        f"      port: {req.port}\n"
        f"      targetPort: {req.port}\n"
        "      protocol: TCP\n"
    )


def _build_ingress_yaml(
    project_slug: str,
    namespace: str,
    host: str,
    services: List[tuple[str, int, str]],
) -> str:
    paths_block = ""
    for svc_name, port, path_prefix in services:
        paths_block += (
            f"          - path: {path_prefix}\n"
            "            pathType: Prefix\n"
            "            backend:\n"
            "              service:\n"
            f"                name: {svc_name}\n"
            "                port:\n"
            f"                  number: {port}\n"
        )
    return (
        "apiVersion: networking.k8s.io/v1\n"
        "kind: Ingress\n"
        "metadata:\n"
        f"  name: {project_slug}-ingress\n"
        f"  namespace: {namespace}\n"
        "  labels:\n"
        f"    app.kubernetes.io/part-of: {project_slug}\n"
        "spec:\n"
        "  ingressClassName: nginx\n"
        "  rules:\n"
        f"    - host: {host}\n"
        "      http:\n"
        "        paths:\n"
        f"{paths_block}"
    )


def generate_k8s_manifests(
    project: Project,
    applications: List[Application],
    req: K8sGenerateRequest,
) -> K8sGenerateResponse:
    """Generate deterministic, security-hardened Kubernetes manifests for a project."""
    project_slug = _k8s_label(project.name, "project")
    manifests: List[K8sManifestItem] = []

    if req.namespace != "default":
        manifests.append(
            K8sManifestItem(
                filename="namespace.yaml",
                kind="Namespace",
                content=_build_namespace_yaml(req.namespace),
            )
        )

    targets = (
        [
            (
                _k8s_label(app.name, "app"),
                app.environment,
                _extract_health_path(app.health_check_url),
            )
            for app in applications
        ]
        if applications
        else [(project_slug, "production", "/health")]
    )

    ingress_services: List[tuple[str, int, str]] = []
    for idx, (app_name, env, health_path) in enumerate(targets):
        prefix_suffix = f"-{app_name}" if len(targets) > 1 else ""
        manifests.append(
            K8sManifestItem(
                filename=f"deployment{prefix_suffix}.yaml",
                kind="Deployment",
                content=_build_deployment_yaml(app_name, project_slug, env, health_path, req),
            )
        )
        manifests.append(
            K8sManifestItem(
                filename=f"service{prefix_suffix}.yaml",
                kind="Service",
                content=_build_service_yaml(app_name, project_slug, req),
            )
        )
        path_prefix = "/" if idx == 0 and len(targets) == 1 else f"/{app_name}"
        ingress_services.append((app_name, req.port, path_prefix))

    if req.enable_ingress and ingress_services:
        manifests.append(
            K8sManifestItem(
                filename="ingress.yaml",
                kind="Ingress",
                content=_build_ingress_yaml(
                    project_slug=project_slug,
                    namespace=req.namespace,
                    host=req.ingress_host,
                    services=ingress_services,
                ),
            )
        )

    combined_yaml = "\n---\n".join(item.content.strip() for item in manifests) + "\n"
    return K8sGenerateResponse(
        project_id=project.id,
        project_name=project.name,
        namespace=req.namespace,
        manifests=manifests,
        combined_yaml=combined_yaml,
    )
