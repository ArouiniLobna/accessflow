"""Shared objects that routes receive through dependency injection.

Each is created once and reused. Tests replace them with
app.dependency_overrides.
"""

from functools import lru_cache

from app.core.config import get_settings
from app.providers.base import LLMProvider
from app.providers.factory import create_llm_provider
from app.services.demo_explanation import DEMO_EXPLANATION_REPLY
from app.services.explanation_cache import ExplanationCache


@lru_cache
def get_llm_provider() -> LLMProvider:
    return create_llm_provider(get_settings().llm_provider, mock_reply=DEMO_EXPLANATION_REPLY)


@lru_cache
def get_explanation_cache() -> ExplanationCache:
    return ExplanationCache()
