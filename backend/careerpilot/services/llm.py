from abc import ABC, abstractmethod
from typing import Any

from careerpilot.config import Settings


class LLMProvider(ABC):
    """Provider abstraction. Implementations must not log prompts or credentials."""

    @abstractmethod
    def generate_json(self, *, system: str, user: str, schema: dict[str, Any]) -> dict[str, Any]:
        """Return one schema-constrained JSON result."""


class MockLLMProvider(LLMProvider):
    def generate_json(self, *, system: str, user: str, schema: dict[str, Any]) -> dict[str, Any]:
        raise RuntimeError("Mock provider is configured; no model call is available")


def provider_from_settings(config: Settings) -> LLMProvider:
    # Deliberately fail closed until a provider adapter is configured and tested.
    if config.llm_provider == "mock":
        return MockLLMProvider()
    raise ValueError(f"LLM provider '{config.llm_provider}' has no installed adapter")
