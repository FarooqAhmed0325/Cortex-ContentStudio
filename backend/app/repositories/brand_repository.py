from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.brand import BrandProfile
from app.models.draft import ContentDraft


class BrandRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_for_org(self, organization_id: int) -> list[BrandProfile]:
        stmt = (
            select(BrandProfile)
            .where(BrandProfile.organization_id == organization_id)
            .order_by(BrandProfile.brand_name, BrandProfile.id)
        )
        return list(self.db.scalars(stmt))

    def get_in_org(self, brand_id: int, organization_id: int) -> Optional[BrandProfile]:
        """Fetch by id, but only inside the given organization."""
        return self.db.scalar(
            select(BrandProfile).where(
                BrandProfile.id == brand_id, BrandProfile.organization_id == organization_id
            )
        )

    def find_by_name(
        self, organization_id: int, brand_name: str, exclude_id: Optional[int] = None
    ) -> Optional[BrandProfile]:
        stmt = select(BrandProfile).where(
            BrandProfile.organization_id == organization_id,
            func.lower(BrandProfile.brand_name) == brand_name.lower(),
        )
        if exclude_id is not None:
            stmt = stmt.where(BrandProfile.id != exclude_id)
        return self.db.scalar(stmt)

    def count_for_org(self, organization_id: int) -> int:
        return self.db.scalar(
            select(func.count()).select_from(BrandProfile).where(BrandProfile.organization_id == organization_id)
        ) or 0

    def is_used(self, brand_id: int) -> bool:
        count = self.db.scalar(
            select(func.count()).select_from(ContentDraft).where(ContentDraft.brand_id == brand_id)
        )
        return bool(count)

    def add(self, brand: BrandProfile) -> BrandProfile:
        self.db.add(brand)
        self.db.flush()
        return brand

    def delete(self, brand: BrandProfile) -> None:
        self.db.delete(brand)
        self.db.flush()
