import json
import re
import subprocess
from typing import Any, Dict, List

from sqlalchemy.orm import Session

from app.models.cicd_security import SecurityScan, Vulnerability

SAFE_TARGET_PATTERN = re.compile(r"^[a-zA-Z0-9_.:/@-]+$")


class TrivyScannerService:
    """Safe wrapper around Trivy CLI (never uses shell=True, never fabricates CVEs)."""

    def run_scan(
        self,
        db: Session,
        project_id: str,
        target: str,
        scan_type: str = "container_image",
        application_id: str | None = None,
    ) -> SecurityScan:
        if not SAFE_TARGET_PATTERN.match(target):
            raise ValueError("Scan target contains disallowed characters")

        mode = "image" if scan_type == "container_image" else "fs"
        cmd = ["trivy", mode, "--format", "json", "--quiet", target]

        scan = SecurityScan(
            project_id=project_id,
            application_id=application_id,
            target=target,
            scan_type=scan_type,
            scanner="trivy",
            status="completed",
        )

        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=180,
                shell=False,
            )
            if proc.returncode != 0 and not proc.stdout.strip():
                scan.status = "failed"
                scan.error_message = proc.stderr.strip() or f"Trivy exited with code {proc.returncode}"
                db.add(scan)
                db.commit()
                db.refresh(scan)
                return scan

            payload: Dict[str, Any] = json.loads(proc.stdout)
        except FileNotFoundError:
            scan.status = "unavailable"
            scan.error_message = "Trivy CLI is not installed or not available on PATH."
            db.add(scan)
            db.commit()
            db.refresh(scan)
            return scan
        except Exception as exc:
            scan.status = "failed"
            scan.error_message = f"Trivy scan error: {exc}"
            db.add(scan)
            db.commit()
            db.refresh(scan)
            return scan

        vulns: List[Vulnerability] = []
        counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}

        for result in payload.get("Results", []) or []:
            for v in result.get("Vulnerabilities", []) or []:
                sev = str(v.get("Severity", "LOW")).upper()
                if sev in counts:
                    counts[sev] += 1
                vulns.append(
                    Vulnerability(
                        vulnerability_id=str(v.get("VulnerabilityID", "UNKNOWN")),
                        package_name=str(v.get("PkgName", "unknown")),
                        installed_version=str(v.get("InstalledVersion", "unknown")),
                        fixed_version=v.get("FixedVersion"),
                        severity=sev,
                        title=v.get("Title") or v.get("Description"),
                        is_confirmed_exploitable=False,
                    )
                )

        scan.critical_count = counts["CRITICAL"]
        scan.high_count = counts["HIGH"]
        scan.medium_count = counts["MEDIUM"]
        scan.low_count = counts["LOW"]
        scan.vulnerabilities = vulns

        db.add(scan)
        db.commit()
        db.refresh(scan)
        return scan
