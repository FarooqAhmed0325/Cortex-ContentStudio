"""Rules that decide whether an account may use the application right now."""

from app.core.enums import OrganizationStatus, Role
from app.core.exceptions import ForbiddenError
from app.models.user import User


def ensure_account_usable(user: User) -> None:
    """Checked on login AND on every request, so suspending an organization or deactivating a
    person takes effect immediately, even for tokens that were issued earlier."""
    if not user.is_active:
        raise ForbiddenError("This account has been deactivated. Please contact your organization owner.")
    if user.role != Role.PLATFORM_ADMIN.value:
        organization = user.organization
        if organization is None:  # cannot happen (database constraint) but never fail open
            raise ForbiddenError("This account does not belong to an organization")
        if organization.status != OrganizationStatus.ACTIVE.value:
            raise ForbiddenError(f"Your organization is {organization.status}. Please contact support.")
