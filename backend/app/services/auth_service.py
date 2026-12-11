from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.account import ensure_account_usable
from app.core.enums import Role
from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError
from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models.organization import Organization
from app.models.user import User
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import ChangePasswordRequest, LoginRequest, RegisterRequest
from app.services.audit_service import AuditService


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepository(db)
        self.organizations = OrganizationRepository(db)

    def register(self, data: RegisterRequest) -> User:
        """Create an organization and its single owner in ONE transaction.

        Everything is flushed first and committed once at the end. If anything fails, the rollback
        removes both rows, so there is never an owner without an organization or the reverse."""
        if not get_settings().allow_registration:
            raise ForbiddenError("Registration is disabled")

        email = data.email.lower()
        if self.users.get_by_email(email):
            raise ConflictError("An account with this email already exists")

        try:
            organization = self.organizations.add(
                Organization(name=data.organization_name, industry=data.organization_industry)
            )
            user = self.users.add(
                User(
                    name=data.name,
                    email=email,
                    password_hash=hash_password(data.password),
                    role=Role.OWNER.value,  # always: the public endpoint can never choose a role
                    organization_id=organization.id,
                )
            )
            AuditService(self.db).record(
                action="organization.registered",
                actor_id=user.id,
                target_type="organization",
                target_id=organization.id,
                organization_id=organization.id,
                details={"organization_name": organization.name},
            )
            self.db.commit()
        except IntegrityError:  # two simultaneous sign-ups with the same email
            self.db.rollback()
            raise ConflictError("An account with this email already exists") from None
        except Exception:
            self.db.rollback()
            raise
        self.db.refresh(user)
        return user

    def login(self, data: LoginRequest) -> tuple[User, str]:
        user = self.users.get_by_email(data.email.lower())
        # The same message for "unknown email" and "wrong password" avoids leaking which emails exist.
        if user is None or not verify_password(data.password, user.password_hash):
            raise UnauthorizedError("Incorrect email or password")
        # Only after the password is proven do we reveal that the account/organization is blocked.
        ensure_account_usable(user)
        return user, create_access_token(user.id, user.role)

    def change_password(self, user: User, data: ChangePasswordRequest) -> None:
        if not verify_password(data.current_password, user.password_hash):
            raise UnauthorizedError("Current password is incorrect")

        if data.current_password == data.new_password:
            raise ForbiddenError("New password must be different from current password")

        try:
            user.password_hash = hash_password(data.new_password)
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        def change_password(self, user: User, data: ChangePasswordRequest) -> None:
            if not verify_password(data.current_password, user.password_hash):
                raise UnauthorizedError("Current password is incorrect")

            if data.current_password == data.new_password:
                raise ForbiddenError("New password must be different from current password")

            try:
                user.password_hash = hash_password(data.new_password)
                self.db.commit()
            except Exception:
                self.db.rollback()
                raise
