"""Phase 6 CI/CD, Security, and RecoveryApproval tables

Revision ID: 0006_cicd_security
Revises: 0005_recovery
Create Date: 2026-12-26 05:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0006_cicd_security"
down_revision: Union[str, None] = "0005_recovery"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "recovery_approvals",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("request_id", sa.String(length=36), nullable=False),
        sa.Column("approver_id", sa.String(length=36), nullable=False),
        sa.Column("decision", sa.String(length=20), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["approver_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["request_id"], ["recovery_requests.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_recovery_approvals_request_id"), "recovery_approvals", ["request_id"], unique=False)

    op.create_table(
        "deployments",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("project_id", sa.String(length=36), nullable=False),
        sa.Column("application_id", sa.String(length=36), nullable=True),
        sa.Column("repository", sa.String(length=200), nullable=False),
        sa.Column("branch", sa.String(length=120), nullable=False),
        sa.Column("commit_sha", sa.String(length=64), nullable=False),
        sa.Column("image_tag", sa.String(length=200), nullable=False),
        sa.Column("environment", sa.String(length=50), nullable=False),
        sa.Column("build_status", sa.String(length=30), nullable=False),
        sa.Column("deployment_status", sa.String(length=30), nullable=False),
        sa.Column("health_verified", sa.Boolean(), nullable=False),
        sa.Column("deployed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_deployments_application_id"), "deployments", ["application_id"], unique=False)
    op.create_index(op.f("ix_deployments_commit_sha"), "deployments", ["commit_sha"], unique=False)
    op.create_index(op.f("ix_deployments_deployed_at"), "deployments", ["deployed_at"], unique=False)
    op.create_index(op.f("ix_deployments_project_id"), "deployments", ["project_id"], unique=False)

    op.create_table(
        "security_scans",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("project_id", sa.String(length=36), nullable=False),
        sa.Column("application_id", sa.String(length=36), nullable=True),
        sa.Column("target", sa.String(length=250), nullable=False),
        sa.Column("scan_type", sa.String(length=40), nullable=False),
        sa.Column("scanner", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("critical_count", sa.Integer(), nullable=False),
        sa.Column("high_count", sa.Integer(), nullable=False),
        sa.Column("medium_count", sa.Integer(), nullable=False),
        sa.Column("low_count", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("scanned_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_security_scans_application_id"), "security_scans", ["application_id"], unique=False)
    op.create_index(op.f("ix_security_scans_project_id"), "security_scans", ["project_id"], unique=False)
    op.create_index(op.f("ix_security_scans_scanned_at"), "security_scans", ["scanned_at"], unique=False)
    op.create_index(op.f("ix_security_scans_status"), "security_scans", ["status"], unique=False)

    op.create_table(
        "vulnerabilities",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("scan_id", sa.String(length=36), nullable=False),
        sa.Column("vulnerability_id", sa.String(length=60), nullable=False),
        sa.Column("package_name", sa.String(length=150), nullable=False),
        sa.Column("installed_version", sa.String(length=80), nullable=False),
        sa.Column("fixed_version", sa.String(length=80), nullable=True),
        sa.Column("severity", sa.String(length=20), nullable=False),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("is_confirmed_exploitable", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["scan_id"], ["security_scans.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_vulnerabilities_scan_id"), "vulnerabilities", ["scan_id"], unique=False)
    op.create_index(op.f("ix_vulnerabilities_severity"), "vulnerabilities", ["severity"], unique=False)
    op.create_index(op.f("ix_vulnerabilities_vulnerability_id"), "vulnerabilities", ["vulnerability_id"], unique=False)


def downgrade() -> None:
    op.drop_table("vulnerabilities")
    op.drop_table("security_scans")
    op.drop_table("deployments")
    op.drop_table("recovery_approvals")
