"""Audit log schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from backend.schemas.common import ORMModel


class AuditLogOut(ORMModel):
    id: UUID
    organization_id: UUID | None
    actor_user_id: UUID | None
    action: str
    resource_type: str
    resource_id: UUID | None
    detail: dict[str, Any]
    ip: str | None
    created_at: datetime
