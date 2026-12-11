from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.enums import Role
from app.models.user import User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, user_id: int) -> Optional[User]:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> Optional[User]:
        return self.db.scalar(select(User).where(User.email == email))

    def get_in_org(self, user_id: int, organization_id: int) -> Optional[User]:
        """A user looked up by id is only returned if they belong to the given organization."""
        return self.db.scalar(
            select(User).where(User.id == user_id, User.organization_id == organization_id)
        )

    def list_for_org(self, organization_id: int) -> list[User]:
        stmt = select(User).where(User.organization_id == organization_id).order_by(User.created_at, User.id)
        return list(self.db.scalars(stmt).unique())

    def get_owner(self, organization_id: int) -> Optional[User]:
        return self.db.scalar(
            select(User).where(User.organization_id == organization_id, User.role == Role.OWNER.value)
        )

    def count_by_role_for_org(self, organization_id: int) -> dict[str, int]:
        stmt = (
            select(User.role, func.count())
            .where(User.organization_id == organization_id, User.is_active.is_(True))
            .group_by(User.role)
        )
        return {role: count for role, count in self.db.execute(stmt)}

    def count_all(self) -> int:
        return self.db.scalar(select(func.count()).select_from(User)) or 0

    def add(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user

    def list_for_orgs(self, organization_ids: list[int]) -> list[User]:
        if not organization_ids:
            return []
        stmt = select(User).where(User.organization_id.in_(organization_ids)).order_by(User.created_at, User.id)
        return list(self.db.scalars(stmt).unique())

    def count_by_role(self) -> dict[str, int]:
        stmt = select(User.role, func.count()).group_by(User.role)
        return {role: count for role, count in self.db.execute(stmt)}
