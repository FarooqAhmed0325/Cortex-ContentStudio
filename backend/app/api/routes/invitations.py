"""Public endpoints used by an invited person (no login yet; the secret token is the credential)."""

from fastapi import APIRouter, status

from app.core.dependencies import DbSession
from app.core.security import create_access_token
from app.schemas.auth import TokenResponse, UserOut
from app.schemas.organization import InvitationAccept, InvitationLookup, InvitationLookupRequest
from app.services.invitation_service import InvitationService

router = APIRouter(prefix="/invitations", tags=["invitations"])


# POST (not GET) so the token never ends up in access logs or browser history as a query string.
@router.post("/lookup", response_model=InvitationLookup)
def lookup_invitation(payload: InvitationLookupRequest, db: DbSession) -> InvitationLookup:
    invitation = InvitationService(db).lookup(payload.token)
    return InvitationLookup(
        organization_name=invitation.organization_name,
        email=invitation.email,
        role=invitation.role,  # type: ignore[arg-type]  # validated string -> enum by pydantic
        expires_at=invitation.expires_at,
    )


@router.post("/accept", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def accept_invitation(payload: InvitationAccept, db: DbSession) -> TokenResponse:
    user = InvitationService(db).accept(payload)
    return TokenResponse(access_token=create_access_token(user.id, user.role), user=UserOut.model_validate(user))
