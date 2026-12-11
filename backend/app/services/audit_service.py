"""Audit trail for sensitive actions. Written in the same transaction as the action itself,
so an action and its log entry either both happen or neither does."""

import logging
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.repositories.audit_repository import AuditRepository

logger = logging.getLogger("cortex.audit")


class AuditService:
    def __init__(self, db: Session):
        self.repo = AuditRepository(db)

    def record(
        self,
        *,
        action: str,
        actor_id: Optional[int],
        target_type: str,
        target_id: Optional[int] = None,
        organization_id: Optional[int] = None,
        details: Optional[dict[str, Any]] = None,
    ) -> AuditLog:
        entry = AuditLog(
            actor_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            organization_id=organization_id,
            details=details or {},
        )
        self.repo.add(entry)
        # Never put secrets (tokens, passwords) in `details`.
        logger.info(
            "audit action=%s actor=%s target=%s:%s org=%s", action, actor_id, target_type, target_id, organization_id
        )
        return entry
