"""Base agent interface."""

from __future__ import annotations

from abc import ABC, abstractmethod

from backend.agents.protocol import AgentRequest, AgentResponse


class BaseAgent(ABC):
    role_key: str

    @abstractmethod
    def run(self, request: AgentRequest) -> AgentResponse:
        raise NotImplementedError
