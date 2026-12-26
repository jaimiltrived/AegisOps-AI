"""Phase 5 controlled self-healing tables

Revision ID: 0005_recovery
Revises: 0004_ai_analyses
Create Date: 2026-12-26 04:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0005_recovery"
down_revision: Union[str, None] = "0004_ai_analyses"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "recovery_requests",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("project_id", sa.String(length=36), nullable=False),
        sa.Column("incident_id", sa.String(length=36), nullable=True),
        sa.Column("application_id", sa.String(length=36), nullable=True),
        sa.Column("action_type", sa.String(length=60), nullable=False),
        sa.Column("target_resource", sa.String(length=200), nullable=False),
        sa.Column("parameters_json", sa.Text(), nullable=False),
        sa.Column("requested_by_id", sa.String(length=36), nullable=False),
        sa.Column("approved_by_id", sa.String(length=36), nullable=True),
        sa.Column("requires_approval", sa.Boolean(), nullable=False),
        sa.Column("dry_run", sa.Boolean(), nullable=False),
        sa.Column("approval_status", sa.String(length=30), nullable=False),
        sa.Column("execution_status", sa.String(length=30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["approved_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["incident_id"], ["incidents.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requested_by_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_recovery_requests_action_type"), "recovery_requests", ["action_type"], unique=False)
    op.create_index(op.f("ix_recovery_requests_application_id"), "recovery_requests", ["application_id"], unique=False)
    op.create_index(op.f("ix_recovery_requests_approval_status"), "recovery_requests", ["approval_status"], unique=False)
    op.create_index(op.f("ix_recovery_requests_created_at"), "recovery_requests", ["created_at"], unique=False)
    op.create_index(op.f("ix_recovery_requests_execution_status"), "recovery_requests", ["execution_status"], unique=False)
    op.create_index(op.f("ix_recovery_requests_incident_id"), "recovery_requests", ["incident_id"], unique=False)
    op.create_index(op.f("ix_recovery_requests_project_id"), "recovery_requests", ["project_id"], unique=False)

    op.create_table(
        "recovery_executions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("request_id", sa.String(length=36), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("output", sa.Text(), nullable=False),
        sa.Column("verification_status", sa.String(length=30), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["request_id"], ["recovery_requests.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_recovery_executions_request_id"), "recovery_executions", ["request_id"], unique=False)


def downgrade() -> None:
    op.drop_table("recovery_executions")
    op.drop_table("recovery_requests")
