"""Seed the eight system agent role templates for an organization."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database.models import Agent, AgentConfig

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
                tool_permissions=[],
                prompt_overrides={"system": template["prompt"]},
                version=1,
            )
        )
        created.append(agent)
    return created
