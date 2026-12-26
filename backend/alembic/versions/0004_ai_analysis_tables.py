"""Phase 4 AI analysis tables

Revision ID: 0004_ai_analyses
Revises: 0003_incidents
Create Date: 2026-12-26 03:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0004_ai_analyses"
down_revision: Union[str, None] = "0003_incidents"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ai_analyses",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("incident_id", sa.String(length=36), nullable=False),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("model_name", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("hypotheses_json", sa.Text(), nullable=False),
        sa.Column("uncertainty_notes", sa.Text(), nullable=True),
        sa.Column("recommended_actions_json", sa.Text(), nullable=False),
        sa.Column("raw_prompt_context", sa.Text(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["incident_id"], ["incidents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_ai_analyses_created_at"), "ai_analyses", ["created_at"], unique=False)
    op.create_index(op.f("ix_ai_analyses_incident_id"), "ai_analyses", ["incident_id"], unique=False)
    op.create_index(op.f("ix_ai_analyses_status"), "ai_analyses", ["status"], unique=False)


def downgrade() -> None:
    op.drop_table("ai_analyses")
