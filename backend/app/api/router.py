from fastapi import APIRouter

from app.api.routes import (
    admin,
    auth,
    brands,
    calendar,
    dashboard,
    drafts,
    exports,
    generation,
    invitations,
    reviews,
    team,
    templates,
)

api_router = APIRouter(prefix="/api/v1")

# generation must be included before drafts so "/content/generate" is never read as "/content/{draft_id}".
api_router.include_router(auth.router)
api_router.include_router(brands.router)
api_router.include_router(templates.router)
api_router.include_router(generation.router)
api_router.include_router(drafts.router)
api_router.include_router(reviews.router)
api_router.include_router(calendar.router)
api_router.include_router(exports.router)
api_router.include_router(dashboard.router)
api_router.include_router(invitations.router)
api_router.include_router(team.router)
api_router.include_router(admin.router)
