from fastapi import APIRouter, Response, status

from app.core.dependencies import ContentCreator, DbSession
from app.schemas.brand import BrandCreate, BrandOut, BrandUpdate
from app.services.brand_service import BrandService

router = APIRouter(prefix="/brands", tags=["brands"])


@router.post("", response_model=BrandOut, status_code=status.HTTP_201_CREATED)
def create_brand(payload: BrandCreate, user: ContentCreator, db: DbSession) -> BrandOut:
    return BrandOut.model_validate(BrandService(db).create(user, payload))


@router.get("", response_model=list[BrandOut])
def list_brands(user: ContentCreator, db: DbSession) -> list[BrandOut]:
    return [BrandOut.model_validate(b) for b in BrandService(db).list(user)]


@router.get("/{brand_id}", response_model=BrandOut)
def get_brand(brand_id: int, user: ContentCreator, db: DbSession) -> BrandOut:
    return BrandOut.model_validate(BrandService(db).get_in_org(user, brand_id))


@router.patch("/{brand_id}", response_model=BrandOut)
@router.put("/{brand_id}", response_model=BrandOut, include_in_schema=False)
def update_brand(brand_id: int, payload: BrandUpdate, user: ContentCreator, db: DbSession) -> BrandOut:
    return BrandOut.model_validate(BrandService(db).update(user, brand_id, payload))


@router.delete("/{brand_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_brand(brand_id: int, user: ContentCreator, db: DbSession) -> Response:
    BrandService(db).delete(user, brand_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
