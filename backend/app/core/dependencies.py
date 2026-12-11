"""Reusable FastAPI dependencies: database session, current user, role checks, LLM adapter."""

from typing import Annotated, Callable, Optional

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.account import ensure_account_usable
from app.core.enums import Role
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.database.connection import get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.services.llm_adapter import LLMAdapter, get_llm_adapter

bearer_scheme = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]
LLMDep = Annotated[LLMAdapter, Depends(get_llm_adapter)]


def get_current_user(
    credentials: Annotated[Optional[HTTPAuthorizationCredentials], Depends(bearer_scheme)],
    db: DbSession,
) -> User:
    if credentials is None:
        raise UnauthorizedError("Not authenticated")
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise UnauthorizedError("Invalid or expired token") from None
    user = UserRepository(db).get(user_id)
    if user is None:
        raise UnauthorizedError("Account no longer exists")
    ensure_account_usable(user)
    return user


def require_roles(*allowed: Role) -> Callable[..., User]:
    """Build a dependency that only lets the given roles through.

    This is the real access control; hiding menu items in React is only cosmetic."""

    def checker(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role not in {role.value for role in allowed}:
            raise ForbiddenError("Your role is not allowed to perform this action")
        return user

    return checker


CurrentUser = Annotated[User, Depends(get_current_user)]
# Owner is a superset of marketer (plus team management), so both can create and manage content.
ContentCreator = Annotated[User, Depends(require_roles(Role.OWNER, Role.MARKETER))]
OrgMember = Annotated[User, Depends(require_roles(Role.OWNER, Role.MARKETER, Role.REVIEWER))]
OwnerUser = Annotated[User, Depends(require_roles(Role.OWNER))]
ReviewerUser = Annotated[User, Depends(require_roles(Role.REVIEWER))]
AdminUser = Annotated[User, Depends(require_roles(Role.PLATFORM_ADMIN))]
