from typing import Optional

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.enums import Role
from app.models.organization import Organization
from app.models.user import User


def _like(term: str) -> str:
    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


class OrganizationRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, org: Organization) -> Organization:
        self.db.add(org)
        self.db.flush()
        return org

    def get(self, org_id: int) -> Optional[Organization]:
        return self.db.get(Organization, org_id)

    def search(
        self, *, search: Optional[str], status: Optional[str], limit: int, offset: int
    ) -> tuple[list[Organization], int]:
        conditions = []
        if status:
            conditions.append(Organization.status == status)
        if search:
            pattern = _like(search)
            owner_match = (
                select(User.organization_id)
                .where(
                    User.role == Role.OWNER.value,
                    or_(User.email.ilike(pattern, escape="\\"), User.name.ilike(pattern, escape="\\")),
                )
                .scalar_subquery()
            )
            conditions.append(
                or_(Organization.name.ilike(pattern, escape="\\"), Organization.id == owner_match)
            )
        total = self.db.scalar(select(func.count()).select_from(Organization).where(*conditions)) or 0
        stmt = (
            select(Organization)
            .where(*conditions)
            .order_by(Organization.created_at.desc(), Organization.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(stmt)), total

    def count_by_status(self) -> dict[str, int]:
        stmt = select(Organization.status, func.count()).group_by(Organization.status)
        return {status: count for status, count in self.db.execute(stmt)}
