"""Concrete agent role implementations (mock-first for P2)."""

from __future__ import annotations

from backend.agents.base import BaseAgent
from backend.agents.mock_llm import mock_json
from backend.agents.protocol import AgentRequest, AgentResponse


class _MockRoleAgent(BaseAgent):
    def __init__(self, role_key: str) -> None:
        self.role_key = role_key

    def run(self, request: AgentRequest) -> AgentResponse:
        goal = str(request.input.get("goal") or request.input.get("title") or "")
        output = mock_json(self.role_key, goal, request.locale)
        return AgentResponse(
            status="success",
            output=output,
            metrics={"mode": "mock", "role": self.role_key},
        )


class ManagerAgent(_MockRoleAgent):
    def __init__(self) -> None:
        super().__init__("manager")


class PlannerAgent(_MockRoleAgent):
    def __init__(self) -> None:
        super().__init__("planner")


class ResearchAgent(_MockRoleAgent):
    def __init__(self) -> None:
        super().__init__("research")


class AnalystAgent(_MockRoleAgent):
    def __init__(self) -> None:
        super().__init__("analyst")


class ExecutorAgent(_MockRoleAgent):
    def __init__(self) -> None:
        super().__init__("executor")


class ReviewerAgent(_MockRoleAgent):
    def __init__(self) -> None:
        super().__init__("reviewer")


class KnowledgeAgent(_MockRoleAgent):
    def __init__(self) -> None:
        super().__init__("knowledge")


class ReporterAgent(_MockRoleAgent):
    def __init__(self) -> None:
        super().__init__("reporter")
