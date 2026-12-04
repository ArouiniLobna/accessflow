from app.providers.base import LLMProvider
from app.providers.mock import DEFAULT_REPLY, MockLLMProvider

AVAILABLE_PROVIDERS = ("mock",)


class UnknownProviderError(ValueError):
    """Raised when configuration names a provider that doesn't exist."""


def create_llm_provider(name: str, *, mock_reply: str = DEFAULT_REPLY) -> LLMProvider:
    if name == "mock":
        return MockLLMProvider(default_reply=mock_reply)
    raise UnknownProviderError(
        f"Unknown LLM provider '{name}'. Available: {', '.join(AVAILABLE_PROVIDERS)}."
    )
