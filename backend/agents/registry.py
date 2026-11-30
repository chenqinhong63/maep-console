"""In-code AgentRegistry: role_key → implementation."""

from __future__ import annotations

from backend.agents.base import BaseAgent
from backend.agents.roles import (
    AnalystAgent,
    ExecutorAgent,
    KnowledgeAgent,
    ManagerAgent,
    PlannerAgent,
    ReporterAgent,
    ResearchAgent,
    ReviewerAgent,
)


class AgentRegistry:
    def __init__(self) -> None:
        self._agents: dict[str, BaseAgent] = {
            "manager": ManagerAgent(),
            "planner": PlannerAgent(),
            "research": ResearchAgent(),
            "analyst": AnalystAgent(),
            "executor": ExecutorAgent(),
            "reviewer": ReviewerAgent(),
            "knowledge": KnowledgeAgent(),
            "reporter": ReporterAgent(),
        }

    def get(self, role_key: str) -> BaseAgent:
        agent = self._agents.get(role_key)
        if agent is None:
            raise KeyError(f"Unknown agent role: {role_key}")
        return agent

    def list_roles(self) -> list[str]:
        return sorted(self._agents.keys())


registry = AgentRegistry()
