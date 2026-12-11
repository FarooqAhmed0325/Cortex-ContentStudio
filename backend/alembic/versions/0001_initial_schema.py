"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-12-08
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NOW = sa.text("now()")
TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("created_at", TZ, nullable=False, server_default=NOW),
        sa.CheckConstraint("role IN ('marketer', 'reviewer')", name="ck_users_role"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "brand_profiles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("brand_name", sa.String(120), nullable=False),
        sa.Column("industry", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("brand_voice", sa.String(200), nullable=False),
        sa.Column("personality", sa.String(200), nullable=False),
        sa.Column("target_audience", sa.String(300), nullable=False),
        sa.Column("writing_style", sa.Text(), nullable=False),
        sa.Column("preferred_words", sa.Text(), nullable=False),
        sa.Column("avoided_words", sa.Text(), nullable=False),
        sa.Column("created_at", TZ, nullable=False, server_default=NOW),
        sa.Column("updated_at", TZ, nullable=False, server_default=NOW),
        sa.UniqueConstraint("owner_id", "brand_name", name="uq_brand_owner_name"),
    )
    op.create_index("ix_brand_profiles_owner_id", "brand_profiles", ["owner_id"])

    op.create_table(
        "prompt_templates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("content_type", sa.String(20), nullable=False),
        sa.Column("template_body", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", TZ, nullable=False, server_default=NOW),
        sa.CheckConstraint(
            "content_type IN ('blog', 'advertisement', 'caption')",
            name="ck_prompt_templates_content_type",
        ),
        sa.UniqueConstraint("content_type", "version", name="uq_prompt_template_type_version"),
    )
    op.create_index("ix_prompt_templates_content_type", "prompt_templates", ["content_type"])

    op.create_table(
        "content_drafts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("creator_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column(
            "brand_id", sa.Integer(), sa.ForeignKey("brand_profiles.id", ondelete="RESTRICT"), nullable=False
        ),
        sa.Column(
            "template_id", sa.Integer(), sa.ForeignKey("prompt_templates.id", ondelete="SET NULL"), nullable=True
        ),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("content_type", sa.String(20), nullable=False),
        sa.Column("tone", sa.String(20), nullable=False),
        sa.Column("topic", sa.Text(), nullable=False),
        sa.Column("generation_options", sa.JSON(), nullable=False),
        sa.Column("generated_content", sa.Text(), nullable=False),
        sa.Column("final_content", sa.Text(), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("submitted_at", TZ, nullable=True),
        sa.Column("created_at", TZ, nullable=False, server_default=NOW),
        sa.Column("updated_at", TZ, nullable=False, server_default=NOW),
        sa.CheckConstraint(
            "content_type IN ('blog', 'advertisement', 'caption')", name="ck_content_drafts_content_type"
        ),
        sa.CheckConstraint(
            "tone IN ('professional', 'friendly', 'formal', 'persuasive', 'informative', 'creative', 'humorous')",
            name="ck_content_drafts_tone",
        ),
        sa.CheckConstraint(
            "status IN ('DRAFT', 'IN_REVIEW', 'REVISION_REQUESTED', 'APPROVED', 'SCHEDULED')",
            name="ck_content_drafts_status",
        ),
    )
    op.create_index("ix_content_drafts_brand_id", "content_drafts", ["brand_id"])
    op.create_index("ix_content_drafts_content_type", "content_drafts", ["content_type"])
    op.create_index("ix_content_drafts_status", "content_drafts", ["status"])
    op.create_index("ix_content_drafts_created_at", "content_drafts", ["created_at"])
    op.create_index("ix_content_drafts_creator_status", "content_drafts", ["creator_id", "status"])

    op.create_table(
        "review_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("draft_id", sa.Integer(), sa.ForeignKey("content_drafts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reviewer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("decision", sa.String(30), nullable=False),
        sa.Column("feedback", sa.Text(), nullable=False),
        sa.Column("reviewed_at", TZ, nullable=False, server_default=NOW),
        sa.CheckConstraint("decision IN ('APPROVED', 'REVISION_REQUESTED')", name="ck_review_records_decision"),
    )
    op.create_index("ix_review_records_draft_id", "review_records", ["draft_id"])
    op.create_index("ix_review_records_reviewer_id", "review_records", ["reviewer_id"])

    op.create_table(
        "calendar_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("draft_id", sa.Integer(), sa.ForeignKey("content_drafts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("scheduled_at", TZ, nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", TZ, nullable=False, server_default=NOW),
        sa.Column("updated_at", TZ, nullable=False, server_default=NOW),
        sa.CheckConstraint("status IN ('SCHEDULED', 'CANCELLED')", name="ck_calendar_events_status"),
    )
    op.create_index("ix_calendar_events_draft_id", "calendar_events", ["draft_id"])
    op.create_index("ix_calendar_events_created_by", "calendar_events", ["created_by"])
    op.create_index("ix_calendar_events_scheduled_at", "calendar_events", ["scheduled_at"])
    # At most one active schedule per draft.
    op.create_index(
        "uq_calendar_one_active_per_draft",
        "calendar_events",
        ["draft_id"],
        unique=True,
        postgresql_where=sa.text("status = 'SCHEDULED'"),
    )

    op.create_table(
        "export_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("draft_id", sa.Integer(), sa.ForeignKey("content_drafts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("exported_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("file_format", sa.String(10), nullable=False),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("storage_key", sa.String(100), nullable=False, unique=True),
        sa.Column("exported_at", TZ, nullable=False, server_default=NOW),
        sa.CheckConstraint("file_format IN ('txt', 'pdf', 'docx')", name="ck_export_records_format"),
    )
    op.create_index("ix_export_records_draft_id", "export_records", ["draft_id"])
    op.create_index("ix_export_records_exported_by", "export_records", ["exported_by"])


def downgrade() -> None:
    op.drop_table("export_records")
    op.drop_table("calendar_events")
    op.drop_table("review_records")
    op.drop_table("content_drafts")
    op.drop_table("prompt_templates")
    op.drop_table("brand_profiles")
    op.drop_table("users")
