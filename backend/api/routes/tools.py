"""Tool registry + gated invoke API."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.deps import require_permission
from backend.database.models import ToolRegistry, User
from backend.database.session import get_db
from backend.schemas.tool import ToolCreate, ToolInvokeRequest, ToolOut, ToolUpdate
from backend.services.audit import write_audit
from backend.tools.gateway import ToolGateway, ToolPermissionError

router = APIRouter(prefix="/tools", tags=["tools"])


@router.get("", response_model=list[ToolOut])
def list_tools(
    user: User = Depends(require_permission("tool:read")),
    db: Session = Depends(get_db),
) -> list[ToolRegistry]:
    return list(
        db.scalars(
            select(ToolRegistry)
            .where(ToolRegistry.organization_id == user.organization_id)
            .order_by(ToolRegistry.name)
        ).all()
    )


@router.post("", response_model=ToolOut, status_code=status.HTTP_201_CREATED)
def create_tool(
    body: ToolCreate,
    user: User = Depends(require_permission("tool:write")),
    db: Session = Depends(get_db),
) -> ToolRegistry:
    existing = db.scalar(
        select(ToolRegistry).where(
            ToolRegistry.organization_id == user.organization_id,
            ToolRegistry.name == body.name,
        )
    )
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="工具名称已存在")
    tool = ToolRegistry(
        organization_id=user.organization_id,
        name=body.name,
        tool_type=body.tool_type,
        config=body.config,
        enabled=body.enabled,
    )
    db.add(tool)
    db.flush()
    write_audit(
        db,
        organization_id=user.organization_id,
        actor_user_id=user.id,
        action="create",
        resource_type="tool_registry",
        resource_id=tool.id,
        detail={"name": tool.name, "tool_type": tool.tool_type},
    )
    db.commit()
    db.refresh(tool)
    return tool


@router.patch("/{tool_id}", response_model=ToolOut)
def update_tool(
    tool_id: UUID,
    body: ToolUpdate,
    user: User = Depends(require_permission("tool:write")),
    db: Session = Depends(get_db),
) -> ToolRegistry:
    tool = db.get(ToolRegistry, tool_id)
    if tool is None or tool.organization_id != user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="工具不存在")
    data = body.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(tool, key, value)
    write_audit(
        db,
        organization_id=user.organization_id,
        actor_user_id=user.id,
        action="update",
        resource_type="tool_registry",
        resource_id=tool.id,
        detail=data,
    )
    db.commit()
    db.refresh(tool)
    return tool


@router.post("/invoke")
def invoke_tool(
    body: ToolInvokeRequest,
    user: User = Depends(require_permission("tool:invoke")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    gateway = ToolGateway(db)
    try:
        result = gateway.invoke(
            user=user,
            organization_id=user.organization_id,
            tool_name=body.tool_name,
            payload=body.payload,
            agent_role=body.agent_role,
            actor_user_id=user.id,
            dry_run=body.dry_run,
        )
        db.commit()
        return result
    except ToolPermissionError as exc:
        write_audit(
            db,
            organization_id=user.organization_id,
            actor_user_id=user.id,
            action="tool_invoke_denied",
            resource_type="tool_registry",
            detail={"tool": body.tool_name, "reason": str(exc), "agent_role": body.agent_role},
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
