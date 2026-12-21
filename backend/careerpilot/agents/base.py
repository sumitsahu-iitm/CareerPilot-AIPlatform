from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Generic, TypeVar
from uuid import uuid4

from pydantic import BaseModel

InputT = TypeVar("InputT", bound=BaseModel)
OutputT = TypeVar("OutputT", bound=BaseModel)


@dataclass(frozen=True)
class AgentContext:
    execution_id: str
    user_id: str | None = None
    attempt: int = 1


class BaseAgent(ABC, Generic[InputT, OutputT]):
    """Typed agent seam; orchestration owns persistence, retries, and approvals."""

    name: str

    def new_context(self, user_id: str | None = None) -> AgentContext:
        return AgentContext(execution_id=str(uuid4()), user_id=user_id)

    @abstractmethod
    def run(self, payload: InputT, context: AgentContext) -> OutputT:
        """Execute one validated unit of work and return a validated result."""
