"""Tool invocation gateway with RBAC + allowlist enforcement."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.models import Agent, AgentConfig, ToolRegistry, User
from backend.security.rbac import has_permission
from backend.services.audit import write_audit


class ToolPermissionError(PermissionError):
    pass


class ToolGateway:
    """Blocks unauthorized / disabled / non-allowlisted tool calls."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def ensure_can_invoke(
        self,
        *,
        user: User | None,
        organization_id: UUID,
        tool_name: str,
        agent_role: str | None = None,
    ) -> ToolRegistry:
        if user is not None and not has_permission(user.role, "tool:invoke"):
            raise ToolPermissionError("当前角色无权调用工具")

        tool = self.db.scalar(
            select(ToolRegistry).where(
                ToolRegistry.organization_id == organization_id,
                ToolRegistry.name == tool_name,
            )
        )
        if tool is None:
            raise ToolPermissionError(f"工具未注册：{tool_name}")
        if not tool.enabled:
            raise ToolPermissionError(f"工具已禁用：{tool_name}")

        if agent_role:
            agent = self.db.scalar(
                select(Agent).where(
                    Agent.organization_id == organization_id,
                    Agent.role_key == agent_role,
                )
            )
            if agent is not None:
                cfg = self.db.scalar(
                    select(AgentConfig)
                    .where(AgentConfig.agent_id == agent.id)
                    .order_by(AgentConfig.version.desc())
                )
                allowed = list((cfg.tool_permissions if cfg else None) or [])
                # Empty allowlist = deny external tools for safety when role is executor-like.
                if allowed and tool_name not in allowed:
                    raise ToolPermissionError(
                        f"角色 {agent_role} 未授权工具 {tool_name}"
                    )
                if not allowed and tool.tool_type in {"mcp", "http", "external"}:
                    raise ToolPermissionError(
                        f"角色 {agent_role} 未配置外部工具白名单，拒绝调用 {tool_name}"
                    )

        return tool

    def invoke(
        self,
        *,
        user: User | None,
        organization_id: UUID,
        tool_name: str,
        payload: dict[str, Any] | None = None,
        agent_role: str | None = None,
        actor_user_id: UUID | None = None,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        tool = self.ensure_can_invoke(
            user=user,
            organization_id=organization_id,
            tool_name=tool_name,
            agent_role=agent_role,
        )
        write_audit(
            self.db,
            organization_id=organization_id,
            actor_user_id=actor_user_id or (user.id if user else None),
            action="tool_invoke",
            resource_type="tool_registry",
            resource_id=tool.id,
            detail={
                "tool": tool_name,
                "agent_role": agent_role,
                "dry_run": dry_run,
                "payload_keys": list((payload or {}).keys()),
            },
        )
        if dry_run:
            return {"ok": True, "dry_run": True, "tool": tool_name}
        # P6: no real MCP execution — safe stub with audit.
        return {
            "ok": True,
            "tool": tool_name,
            "tool_type": tool.tool_type,
            "result": "mock_ok",
            "note": "外部工具执行为 Mock（P6 权限网关已校验）",
        }
