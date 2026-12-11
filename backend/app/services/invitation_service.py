"""Invitations: the owner invites by email, the invitee opens a link, sets a password and joins.

Security properties:
  * token = 256 random bits (secrets.token_urlsafe); only its SHA-256 hash is stored
  * tokens expire, are single-use (status flips to 'accepted' under a row lock) and are bound to
    one email + one organization + one role
  * the accept endpoint takes no role/organization input at all - they come from the invitation
  * only the owner of the organization can create / resend / revoke its invitations"""

from datetime import timedelta
from urllib.parse import quote

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.enums import INVITABLE_ROLES, InvitationStatus, OrganizationStatus, Role
from app.core.exceptions import ConflictError, GoneError, NotFoundError
from app.core.security import generate_invitation_token, hash_password, hash_token
from app.core.time import ensure_utc, utcnow
from app.models.invitation import OrganizationInvitation
from app.models.user import User
from app.repositories.invitation_repository import InvitationRepository
from app.repositories.user_repository import UserRepository
from app.schemas.organization import InvitationAccept, InvitationCreate, InvitationCreated, InvitationOut
from app.services.audit_service import AuditService
from app.services.email_service import EmailProvider


class InvitationService:
    def __init__(self, db: Session, email_provider: EmailProvider | None = None):
        self.db = db
        self.invitations = InvitationRepository(db)
        self.users = UserRepository(db)
        self.audit = AuditService(db)
        self.email_provider = email_provider

    # ---- owner side ----------------------------------------------------------

    def create(self, owner: User, data: InvitationCreate) -> InvitationCreated:
        email = data.email.lower()
        if data.role not in INVITABLE_ROLES:  # defence in depth; the schema already checks this
            raise ConflictError("This role cannot be invited")
        organization_id = owner.organization_id
        assert organization_id is not None  # owners always belong to an organization

        if self.users.get_by_email(email):
            raise ConflictError("A user with this email already exists")
        self.invitations.expire_overdue(organization_id, utcnow())
        if self.invitations.find_pending(organization_id, email):
            raise ConflictError("There is already a pending invitation for this email")

        token, invitation = self._new_invitation(owner, email, data.role)
        try:
            self.invitations.add(invitation)
            self.audit.record(
                action="invitation.created",
                actor_id=owner.id,
                target_type="invitation",
                target_id=invitation.id,
                organization_id=organization_id,
                details={"email": email, "role": data.role.value},
            )
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ConflictError("There is already a pending invitation for this email") from None
        return self._deliver(owner, invitation, token)

    def resend(self, owner: User, invitation_id: int) -> InvitationCreated:
        """Issue a fresh token (the old link stops working) and email it again."""
        invitation = self._get_pending_in_org(owner, invitation_id)
        token, hashed = generate_invitation_token()
        invitation.token_hash = hashed
        invitation.expires_at = utcnow() + timedelta(hours=get_settings().invitation_expire_hours)
        self.audit.record(
            action="invitation.resent",
            actor_id=owner.id,
            target_type="invitation",
            target_id=invitation.id,
            organization_id=owner.organization_id,
            details={"email": invitation.email},
        )
        self.db.commit()
        return self._deliver(owner, invitation, token)

    def revoke(self, owner: User, invitation_id: int) -> None:
        invitation = self._get_pending_in_org(owner, invitation_id)
        invitation.status = InvitationStatus.REVOKED.value
        self.audit.record(
            action="invitation.revoked",
            actor_id=owner.id,
            target_type="invitation",
            target_id=invitation.id,
            organization_id=owner.organization_id,
            details={"email": invitation.email},
        )
        self.db.commit()

    # ---- invited person (public) -----------------------------------------------

    def lookup(self, token: str) -> OrganizationInvitation:
        invitation = self.invitations.get_by_token_hash(hash_token(token))
        self._require_usable(invitation)
        assert invitation is not None
        return invitation

    def accept(self, data: InvitationAccept) -> User:
        # Lock the row: two simultaneous accepts of the same link cannot both succeed.
        invitation = self.invitations.get_by_token_hash(hash_token(data.token), for_update=True)
        self._require_usable(invitation)
        assert invitation is not None

        if self.users.get_by_email(invitation.email):
            raise ConflictError("An account with this email already exists")

        user = User(
            name=data.name,
            email=invitation.email,  # the email is fixed by the invitation
            password_hash=hash_password(data.password),
            role=invitation.role,  # role and organization are fixed by the invitation
            organization_id=invitation.organization_id,
        )
        try:
            self.users.add(user)
            invitation.status = InvitationStatus.ACCEPTED.value
            invitation.accepted_at = utcnow()
            invitation.accepted_user_id = user.id
            self.audit.record(
                action="invitation.accepted",
                actor_id=user.id,
                target_type="invitation",
                target_id=invitation.id,
                organization_id=invitation.organization_id,
                details={"email": invitation.email, "role": invitation.role},
            )
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise ConflictError("An account with this email already exists") from None
        self.db.refresh(user)
        return user

    # ---- helpers -----------------------------------------------------------------

    def _new_invitation(self, owner: User, email: str, role: Role) -> tuple[str, OrganizationInvitation]:
        token, hashed = generate_invitation_token()
        invitation = OrganizationInvitation(
            organization_id=owner.organization_id,
            email=email,
            role=role.value,
            token_hash=hashed,
            status=InvitationStatus.PENDING.value,
            invited_by=owner.id,
            expires_at=utcnow() + timedelta(hours=get_settings().invitation_expire_hours),
        )
        return token, invitation

    def _get_pending_in_org(self, owner: User, invitation_id: int) -> OrganizationInvitation:
        assert owner.organization_id is not None
        # Looked up WITH the owner's organization: another company's invitation looks like "not found".
        invitation = self.invitations.get_in_org(invitation_id, owner.organization_id)
        if invitation is None:
            raise NotFoundError("Invitation not found")
        if invitation.status != InvitationStatus.PENDING.value:
            raise ConflictError(f"This invitation is {invitation.status}")
        return invitation

    @staticmethod
    def _require_usable(invitation: OrganizationInvitation | None) -> None:
        # Unknown token, already used and revoked all look identical: nothing to probe.
        if invitation is None or invitation.status in (
            InvitationStatus.ACCEPTED.value,
            InvitationStatus.REVOKED.value,
        ):
            raise NotFoundError("This invitation link is invalid or has already been used")
        if invitation.status == InvitationStatus.EXPIRED.value or ensure_utc(invitation.expires_at) <= utcnow():
            raise GoneError("This invitation has expired. Ask your organization owner to send a new one.")
        if invitation.organization.status != OrganizationStatus.ACTIVE.value:
            raise GoneError("This organization cannot accept new members right now")

    def _deliver(self, owner: User, invitation: OrganizationInvitation, token: str) -> InvitationCreated:
        link = f"{get_settings().frontend_url.rstrip('/')}/invite/{quote(token)}"
        email_sent, email_error = False, None
        if self.email_provider is not None:
            organization_name = invitation.organization_name
            role_label = invitation.role.capitalize()
            body = (
                f"Hello,\n\n{owner.name} has invited you to join {organization_name} on Cortex ContentStudio "
                f"as a {role_label}.\n\nOpen this link to set your password and join:\n{link}\n\n"
                f"The link works once and expires on {ensure_utc(invitation.expires_at):%Y-%m-%d %H:%M} UTC.\n"
                "If you did not expect this invitation you can ignore this email."
            )
            result = self.email_provider.send(
                to=invitation.email,
                subject=f"You are invited to join {organization_name} on Cortex ContentStudio",
                text_body=body,
            )
            email_sent, email_error = result.sent, result.error
        return InvitationCreated(
            invitation=InvitationOut.model_validate(invitation),
            invite_link=link,
            email_sent=email_sent,
            email_error=email_error,
        )
