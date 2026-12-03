from app.providers.base import LLMProvider
from app.providers.mock import MockLLMProvider

AVAILABLE_PROVIDERS = ("mock",)


class UnknownProviderError(ValueError):
    """Raised when configuration names a provider that doesn't exist."""


def create_llm_provider(name: str) -> LLMProvider:
    if name == "mock":
        return MockLLMProvider()
    raise UnknownProviderError(
        f"Unknown LLM provider '{name}'. Available: {', '.join(AVAILABLE_PROVIDERS)}."
    )
