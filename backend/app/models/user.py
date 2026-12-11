from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.enums import Role, sql_in
from app.core.time import utcnow
from app.database.base import Base
from app.models.organization import Organization


class User(Base):
    """A person. The row is also the membership: one user belongs to at most one organization.

    * platform_admin: organization_id is NULL
    * every other role: organization_id is required
    * an organization has exactly one 'owner' (partial unique index below)."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(f"role IN ({sql_in(Role)})", name="ck_users_role"),
        CheckConstraint(
            "(role = 'platform_admin' AND organization_id IS NULL) "
            "OR (role <> 'platform_admin' AND organization_id IS NOT NULL)",
            name="ck_users_org_role",
        ),
        Index(
            "uq_users_one_owner_per_org",
            "organization_id",
            unique=True,
            postgresql_where=text("role = 'owner'"),
            sqlite_where=text("role = 'owner'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))
    organization_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("organizations.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, server_default=func.now()
    )

    organization: Mapped[Optional[Organization]] = relationship(lazy="joined")

    @property
    def organization_name(self) -> Optional[str]:
        return self.organization.name if self.organization else None


