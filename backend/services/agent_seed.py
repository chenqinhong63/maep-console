"""Seed the eight system agent role templates for an organization."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.models import Agent, AgentConfig, ToolRegistry

# Default tool allowlists per role (empty = no external tools).
ROLE_TOOL_PERMISSIONS: dict[str, list[str]] = {
    "manager": [],
    "planner": [],
    "research": ["knowledge_retrieve"],
    "analyst": ["knowledge_retrieve"],
    "executor": ["http_request", "mcp_demo"],
    "reviewer": [],
    "knowledge": ["knowledge_retrieve"],
    "reporter": [],
}

DEFAULT_ORG_TOOLS: list[dict[str, str]] = [
    {"name": "knowledge_retrieve", "tool_type": "internal"},
    {"name": "http_request", "tool_type": "http"},
    {"name": "mcp_demo", "tool_type": "mcp"},
]

AGENT_TEMPLATES: list[dict[str, str]] = [
    {
        "role_key": "manager",
        "name": "Manager",
        "prompt": "Receive goals, assign work, track progress, reassign on failure, and summarize outcomes.",
    },
    {
        "role_key": "planner",
        "name": "Planner",
        "prompt": "Decompose goals into subtasks with dependencies and priorities.",
    },
    {
        "role_key": "research",
        "name": "Research",
        "prompt": "Retrieve information and produce structured research reports.",
    },
    {
        "role_key": "analyst",
        "name": "Analyst",
        "prompt": "Analyze data, compute metrics, and surface insights.",
    },
    {
        "role_key": "executor",
        "name": "Executor",
        "prompt": "Invoke MCP tools, APIs, and business operations safely.",
    },
    {
        "role_key": "reviewer",
        "name": "Reviewer",
        "prompt": "Review outputs for quality and request rework when needed.",
    },
    {
        "role_key": "knowledge",
        "name": "Knowledge",
        "prompt": "Serve enterprise knowledge via RAGFlow retrieval.",
    },
    {
        "role_key": "reporter",
        "name": "Reporter",
        "prompt": "Produce Markdown, PDF, and Excel summary reports.",
    },
]


def seed_organization_agents(db: Session, organization_id: UUID) -> list[Agent]:
    """Idempotently create the eight role templates for an organization."""
    existing_keys = {
        row[0]
        for row in db.execute(
            select(Agent.role_key).where(Agent.organization_id == organization_id)
        ).all()
    }
    created: list[Agent] = []
    for template in AGENT_TEMPLATES:
        if template["role_key"] in existing_keys:
            continue
        agent = Agent(
            organization_id=organization_id,
            name=template["name"],
            role_key=template["role_key"],
            status="idle",
            enabled=True,
        )
        db.add(agent)
        db.flush()
        db.add(
            AgentConfig(
                agent_id=agent.id,
                model_provider="openai",
                model_name="gpt-4o-mini",
                model_params={"temperature": 0.2},
                tool_permissions=ROLE_TOOL_PERMISSIONS.get(template["role_key"], []),
                prompt_overrides={"system": template["prompt"]},
                version=1,
            )
        )
        created.append(agent)

    existing_tools = {
        row[0]
        for row in db.execute(
            select(ToolRegistry.name).where(ToolRegistry.organization_id == organization_id)
        ).all()
    }
    for tool in DEFAULT_ORG_TOOLS:
        if tool["name"] in existing_tools:
            continue
        db.add(
            ToolRegistry(
                organization_id=organization_id,
                name=tool["name"],
                tool_type=tool["tool_type"],
                config={},
                enabled=True,
            )
        )
    return created
