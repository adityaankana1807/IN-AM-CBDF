from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from src.core.schemas import AgentMessage


class BaseAgent(ABC):
    name: str = "base"
    role: str = "generic"

    def message(self, content: str, payload: dict[str, Any] | None = None) -> AgentMessage:
        return AgentMessage(
            agent=self.name,
            role=self.role,
            content=content,
            payload=payload or {},
        )

    @abstractmethod
    def run(self, context: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError
