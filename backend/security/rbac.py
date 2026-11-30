"""RBAC permission matrix (P6)."""

from __future__ import annotations

from typing import Iterable

# Roles used in the platform (owner ≈ org owner; admin ≈ org_admin).
ROLE_ORDER = ("viewer", "operator", "admin", "owner")

PERMISSIONS: dict[str, frozenset[str]] = {
    "viewer": frozenset(
        {
            "org:read",
            "project:read",
            "task:read",
            "agent:read",
            "memory:read",
            "knowledge:read",
            "monitoring:read",
            "tool:read",
        }
    ),
    "operator": frozenset(
        {
            "org:read",
            "project:read",
            "project:write",
            "task:read",
            "task:write",
            "task:run",
            "agent:read",
            "memory:read",
            "memory:write",
            "knowledge:read",
            "knowledge:write",
            "monitoring:read",
            "tool:read",
            "tool:invoke",
            "approval:request",
        }
    ),
    "admin": frozenset(
        {
            "org:read",
            "org:write",
            "project:read",
            "project:write",
            "project:delete",
            "task:read",
            "task:write",
            "task:run",
            "task:delete",
            "agent:read",
            "agent:write",
            "memory:read",
            "memory:write",
            "memory:review",
            "knowledge:read",
            "knowledge:write",
            "monitoring:read",
            "monitoring:score",
            "tool:read",
            "tool:write",
            "tool:invoke",
            "user:manage",
            "approval:request",
            "approval:decide",
            "audit:read",
        }
    ),
    "owner": frozenset(),  # filled below = all admin + ownership
}

PERMISSIONS["owner"] = PERMISSIONS["admin"] | frozenset({"org:transfer", "user:manage"})


def has_permission(role: str, permission: str) -> bool:
    perms = PERMISSIONS.get(role)
    if perms is None:
        return False
    return permission in perms


def require_any(role: str, permissions: Iterable[str]) -> bool:
    return any(has_permission(role, p) for p in permissions)
