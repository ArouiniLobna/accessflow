"""A fake language model for development and tests.

It never calls a real model and says so: every response is labelled "mock"
and its token counts are marked as estimates. Replies are scripted, so tests
get the same result every time.
"""

from collections import deque
from collections.abc import Iterable

from app.providers.base import LLMRequest, LLMResponse, LLMUsage

MOCK_MODEL_NAME = "mock"
DEFAULT_REPLY = "This is a mock reply. No language model was called."


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


class MockLLMProvider:
    def __init__(
        self, replies: Iterable[str | Exception] = (), default_reply: str = DEFAULT_REPLY
    ) -> None:
        self._replies: deque[str | Exception] = deque(replies)
        self._default_reply = default_reply
        self.requests: list[LLMRequest] = []

    async def generate(self, request: LLMRequest) -> LLMResponse:
        self.requests.append(request)
        reply = self._replies.popleft() if self._replies else self._default_reply

        if isinstance(reply, Exception):
            raise reply

        return LLMResponse(
            text=reply,
            model=MOCK_MODEL_NAME,
            usage=LLMUsage(
                input_tokens=estimate_tokens(request.system + request.user),
                output_tokens=estimate_tokens(reply),
                estimated=True,
            ),
        )
