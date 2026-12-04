"""In-memory cache for explanations, so the same issue isn't paid for twice.

Only successful explanations are stored. The cache is emptied when the
server restarts and isn't shared between server processes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.services.explanations import ExplanationResult


@dataclass(frozen=True)
class ExplanationKey:
    issue_id: str
    prompt_version: str
    provider: str


class ExplanationCache:
    def __init__(self, max_entries: int = 500) -> None:
        self._entries: dict[ExplanationKey, ExplanationResult] = {}
        self._max_entries = max_entries

    def get(self, key: ExplanationKey) -> ExplanationResult | None:
        return self._entries.get(key)

    def put(self, key: ExplanationKey, result: ExplanationResult) -> None:
        if key not in self._entries and len(self._entries) >= self._max_entries:
            oldest_key = next(iter(self._entries))
            del self._entries[oldest_key]
        self._entries[key] = result
