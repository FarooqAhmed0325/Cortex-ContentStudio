"""multi-tenant organizations

Adds organizations, invitations and audit logs, scopes every company-owned table
by organization_id and migrates the existing single-company data into ONE initial
organization without deleting or resetting anything.

What happens to existing data (only when users already exist):
  * one organization "Cortex Demo Organization" is created
  * marketer1@example.com (or, if that account does not exist, the earliest-created
    marketer) becomes its single owner; every other user keeps their current role
  * all users, brands, drafts, reviews, calendar events and exports are linked to it
  * the migration STOPS with a clear message (nothing is changed, because the whole
    migration is one transaction) when it finds something ambiguous:
      - users exist but none of them is a marketer (no sensible owner), or
      - two brands in the data would collide under the new (organization, brand name) rule.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-10
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NOW = sa.text("now()")
TZ = sa.DateTime(timezone=True)
TENANT_TABLES = ["brand_profiles", "content_drafts", "review_records", "calendar_events", "export_records"]
INITIAL_ORG_NAME = "Cortex Demo Organization"
PREFERRED_OWNER_EMAIL = "farooqahmex0325@gmail.com"


def _migrate_existing_data() -> None:
    bind = op.get_bind()
    user_count = bind.execute(sa.text("SELECT count(*) FROM users")).scalar_one()
    if user_count == 0:
        return  # fresh database: nothing to migrate

    owner_id = bind.execute(
        sa.text("SELECT id FROM users WHERE email = :e AND role = 'marketer'"), {"e": PREFERRED_OWNER_EMAIL}
    ).scalar()
    if owner_id is None:
        owner_id = bind.execute(
            sa.text("SELECT id FROM users WHERE role = 'marketer' ORDER BY created_at, id LIMIT 1")
        ).scalar()
    if owner_id is None:
        raise RuntimeError(
            "Migration 0002 stopped: the database has users but none of them is a marketer, so there is "
            "no account that can safely become the organization owner. Nothing was changed. "
            "Create or restore a marketer account (or decide on an owner) and run the migration again."
        )

    duplicates = bind.execute(
        sa.text(
            "SELECT brand_name, count(*) FROM brand_profiles "
            "GROUP BY brand_name HAVING count(*) > 1"
        )
    ).fetchall()
    if duplicates:
        listing = ", ".join(f"'{name}' x{count}" for name, count in duplicates)
        raise RuntimeError(
            "Migration 0002 stopped: these brand names exist more than once and would collide inside the "
            f"single migrated organization: {listing}. Nothing was changed. "
            "Rename or merge the duplicate brands, then run the migration again."
        )

    org_id = bind.execute(
        sa.text(
            "INSERT INTO organizations (name, industry, status) "
            "VALUES (:name, '', 'active') RETURNING id"
        ),
        {"name": INITIAL_ORG_NAME},
    ).scalar_one()

    params = {"org": org_id, "owner": owner_id}
    bind.execute(sa.text("UPDATE users SET organization_id = :org"), params)
    bind.execute(sa.text("UPDATE users SET role = 'owner' WHERE id = :owner"), params)
    bind.execute(
        sa.text(
            "UPDATE brand_profiles SET organization_id = "
            "(SELECT u.organization_id FROM users u WHERE u.id = brand_profiles.owner_id)"
        )
    )
    bind.execute(
        sa.text(
            "UPDATE content_drafts SET organization_id = "
            "(SELECT u.organization_id FROM users u WHERE u.id = content_drafts.creator_id)"
        )
    )
    for table in ("review_records", "calendar_events", "export_records"):
        bind.execute(
            sa.text(
                f"UPDATE {table} SET organization_id = "
                f"(SELECT d.organization_id FROM content_drafts d WHERE d.id = {table}.draft_id)"
            )
        )


def upgrade() -> None:
    # ---- new tables --------------------------------------------------------
    op.create_table(
        "organizations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("industry", sa.String(120), nullable=False, server_default=""),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("created_at", TZ, nullable=False, server_default=NOW),
        sa.Column("updated_at", TZ, nullable=False, server_default=NOW),
        sa.CheckConstraint("status IN ('active', 'suspended', 'deactivated')", name="ck_organizations_status"),
    )
    op.create_index("ix_organizations_name", "organizations", ["name"])
    op.create_index("ix_organizations_status", "organizations", ["status"])

    # ---- users -------------------------------------------------------------
    op.add_column("users", sa.Column("organization_id", sa.Integer(), nullable=True))
    op.add_column("users", sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")))
    op.drop_constraint("ck_users_role", "users", type_="check")
    op.create_check_constraint(
        "ck_users_role", "users", "role IN ('platform_admin', 'owner', 'marketer', 'reviewer')"
    )

    # ---- tenant columns (nullable first, filled below, then NOT NULL) ----------
    for table in TENANT_TABLES:
        op.add_column(table, sa.Column("organization_id", sa.Integer(), nullable=True))

    _migrate_existing_data()

    # ---- constraints that need the data to be in place ------------------------
    op.create_foreign_key(
        "fk_users_organization_id", "users", "organizations", ["organization_id"], ["id"], ondelete="RESTRICT"
    )
    op.create_index("ix_users_organization_id", "users", ["organization_id"])
    op.create_check_constraint(
        "ck_users_org_role",
        "users",
        "(role = 'platform_admin' AND organization_id IS NULL) "
        "OR (role <> 'platform_admin' AND organization_id IS NOT NULL)",
    )
    op.create_index(
        "uq_users_one_owner_per_org",
        "users",
        ["organization_id"],
        unique=True,
        postgresql_where=sa.text("role = 'owner'"),
    )

    for table in TENANT_TABLES:
        op.alter_column(table, "organization_id", nullable=False)
        op.create_foreign_key(
            f"fk_{table}_organization_id", table, "organizations", ["organization_id"], ["id"], ondelete="RESTRICT"
        )
        if table != "content_drafts":
            op.create_index(f"ix_{table}_organization_id", table, ["organization_id"])
    op.create_index("ix_content_drafts_org_status", "content_drafts", ["organization_id", "status"])

    op.drop_constraint("uq_brand_owner_name", "brand_profiles", type_="unique")
    op.create_unique_constraint("uq_brand_org_name", "brand_profiles", ["organization_id", "brand_name"])

    # ---- invitations and audit log ---------------------------------------------
    op.create_table(
        "organization_invitations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "organization_id", sa.Integer(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("invited_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("expires_at", TZ, nullable=False),
        sa.Column("accepted_at", TZ, nullable=True),
        sa.Column("accepted_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", TZ, nullable=False, server_default=NOW),
        sa.CheckConstraint("role IN ('marketer', 'reviewer')", name="ck_invitations_role"),
        sa.CheckConstraint(
            "status IN ('pending', 'accepted', 'revoked', 'expired')", name="ck_invitations_status"
        ),
    )
    op.create_index("ix_organization_invitations_organization_id", "organization_invitations", ["organization_id"])
    op.create_index("ix_organization_invitations_email", "organization_invitations", ["email"])
    op.create_index(
        "uq_invitation_one_pending_per_email",
        "organization_invitations",
        ["organization_id", "email"],
        unique=True,
        postgresql_where=sa.text("status = 'pending'"),
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("action", sa.String(60), nullable=False),
        sa.Column("target_type", sa.String(40), nullable=False),
        sa.Column("target_id", sa.Integer(), nullable=True),
        sa.Column("organization_id", sa.Integer(), nullable=True),
        sa.Column("details", sa.JSON(), nullable=False),
        sa.Column("created_at", TZ, nullable=False, server_default=NOW),
    )
    op.create_index("ix_audit_logs_actor_id", "audit_logs", ["actor_id"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_organization_id", "audit_logs", ["organization_id"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])


def downgrade() -> None:
    """Best effort. Refuses to run when it would have to delete platform admins."""
    bind = op.get_bind()
    admins = bind.execute(sa.text("SELECT count(*) FROM users WHERE role = 'platform_admin'")).scalar_one()
    if admins:
        raise RuntimeError(
            "Downgrade stopped: platform admin accounts exist and the old schema has no such role. "
            "Remove them manually first if you really want to go back."
        )

    op.drop_table("audit_logs")
    op.drop_table("organization_invitations")

    op.drop_constraint("uq_brand_org_name", "brand_profiles", type_="unique")
    op.create_unique_constraint("uq_brand_owner_name", "brand_profiles", ["owner_id", "brand_name"])

    op.drop_index("ix_content_drafts_org_status", table_name="content_drafts")
    for table in TENANT_TABLES:
        if table != "content_drafts":
            op.drop_index(f"ix_{table}_organization_id", table_name=table)
        op.drop_constraint(f"fk_{table}_organization_id", table, type_="foreignkey")
        op.drop_column(table, "organization_id")

    op.drop_index("uq_users_one_owner_per_org", table_name="users")
    op.drop_constraint("ck_users_org_role", "users", type_="check")
    op.drop_index("ix_users_organization_id", table_name="users")
    op.drop_constraint("fk_users_organization_id", "users", type_="foreignkey")
    op.drop_constraint("ck_users_role", "users", type_="check")
    op.execute("UPDATE users SET role = 'marketer' WHERE role = 'owner'")
    op.create_check_constraint("ck_users_role", "users", "role IN ('marketer', 'reviewer')")
    op.drop_column("users", "is_active")
    op.drop_column("users", "organization_id")

    op.drop_table("organizations")
