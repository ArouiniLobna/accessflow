"""The contract every language model provider must follow.

The rest of the app talks to models only through this interface, so a
provider (mock, local or hosted) can be swapped without changing callers.
Providers move text in and out; checking what the text says happens
elsewhere, in one place.
"""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class LLMRequest:
    system: str
    user: str
    max_output_tokens: int = 800


@dataclass(frozen=True)
class LLMUsage:
    input_tokens: int
    output_tokens: int
    estimated: bool


@dataclass(frozen=True)
class LLMResponse:
    text: str
    model: str
    usage: LLMUsage


class LLMProviderError(Exception):
    """A provider couldn't produce a response: network error, timeout, refusal, etc."""


class LLMProvider(Protocol):
    async def generate(self, request: LLMRequest) -> LLMResponse: ...
