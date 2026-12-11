"""Team management. Owner only; always limited to the owner's own organization."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.core.dependencies import DbSession, OwnerUser
from app.schemas.organization import InvitationCreate, InvitationCreated, MemberOut, TeamOut
from app.services.email_service import EmailProvider, get_email_provider
from app.services.invitation_service import InvitationService
from app.services.team_service import TeamService

router = APIRouter(prefix="/team", tags=["team"])

EmailDep = Annotated[EmailProvider, Depends(get_email_provider)]


@router.get("", response_model=TeamOut)
def get_team(owner: OwnerUser, db: DbSession) -> TeamOut:
    return TeamService(db).overview(owner)


@router.post("/invitations", response_model=InvitationCreated, status_code=status.HTTP_201_CREATED)
def create_invitation(payload: InvitationCreate, owner: OwnerUser, db: DbSession, email: EmailDep) -> InvitationCreated:
    return InvitationService(db, email).create(owner, payload)


@router.post("/invitations/{invitation_id}/resend", response_model=InvitationCreated)
def resend_invitation(invitation_id: int, owner: OwnerUser, db: DbSession, email: EmailDep) -> InvitationCreated:
    return InvitationService(db, email).resend(owner, invitation_id)


@router.delete("/invitations/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_invitation(invitation_id: int, owner: OwnerUser, db: DbSession) -> Response:
    InvitationService(db).revoke(owner, invitation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/members/{member_id}/deactivate", response_model=MemberOut)
def deactivate_member(member_id: int, owner: OwnerUser, db: DbSession) -> MemberOut:
    return MemberOut.model_validate(TeamService(db).set_member_active(owner, member_id, False))


@router.post("/members/{member_id}/reactivate", response_model=MemberOut)
def reactivate_member(member_id: int, owner: OwnerUser, db: DbSession) -> MemberOut:
    return MemberOut.model_validate(TeamService(db).set_member_active(owner, member_id, True))
