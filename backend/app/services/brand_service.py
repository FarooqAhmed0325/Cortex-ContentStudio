from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.brand import BrandProfile
from app.models.user import User
from app.repositories.brand_repository import BrandRepository
from app.schemas.brand import BrandCreate, BrandUpdate


class BrandService:
    def __init__(self, db: Session):
        self.db = db
        self.brands = BrandRepository(db)

    def list(self, user: User) -> list[BrandProfile]:
        return self.brands.list_for_org(self._org(user))

    def get_in_org(self, user: User, brand_id: int) -> BrandProfile:
        """Brands are shared inside one organization and invisible to every other one.
        A brand of another organization looks like it does not exist."""
        brand = self.brands.get_in_org(brand_id, self._org(user))
        if brand is None:
            raise NotFoundError("Brand not found")
        return brand

    @staticmethod
    def _org(user: User) -> int:
        if user.organization_id is None:  # platform admins have none and never reach brand routes
            raise NotFoundError("Brand not found")
        return user.organization_id

    def create(self, user: User, data: BrandCreate) -> BrandProfile:
        if self.brands.find_by_name(self._org(user), data.brand_name):
            raise ConflictError("Your organization already has a brand with this name")
        brand = BrandProfile(owner_id=user.id, organization_id=self._org(user), **data.model_dump())
        self.brands.add(brand)
        self.db.commit()
        return brand

    def update(self, user: User, brand_id: int, data: BrandUpdate) -> BrandProfile:
        brand = self.get_in_org(user, brand_id)
        changes = data.model_dump(exclude_unset=True)
        # Required fields cannot be cleared by sending null.
        for required in ("brand_name", "brand_voice"):
            if required in changes and changes[required] is None:
                del changes[required]
        new_name = changes.get("brand_name")
        if new_name and self.brands.find_by_name(self._org(user), new_name, exclude_id=brand.id):
            raise ConflictError("Your organization already has a brand with this name")
        for field, value in changes.items():
            if value is not None:
                setattr(brand, field, value)
        self.db.commit()
        return brand

    def delete(self, user: User, brand_id: int) -> None:
        brand = self.get_in_org(user, brand_id)
        if self.brands.is_used(brand.id):
            raise ConflictError(
                "This brand is used by existing content and cannot be deleted. "
                "Edit it instead, or remove its content first."
            )
        self.brands.delete(brand)
        self.db.commit()
