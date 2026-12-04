"""Ask a language model to explain an issue, and check the answer.

The reply is untrusted until it has been validated against
ExplanationContent. Provider errors (LLMProviderError) are passed on to the
caller unchanged; retries, timeouts and caching belong to the caller.
"""

import asyncio
import logging
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

from pydantic import ValidationError

from app.prompts.explanation import PROMPT_VERSION, SYSTEM_PROMPT, build_user_message
from app.providers.base import LLMProvider, LLMProviderError, LLMRequest, LLMUsage
from app.schemas.audit import Issue
from app.schemas.explanation import ExplanationContent
from app.services.explanation_cache import ExplanationKey

if TYPE_CHECKING:
    from app.services.explanation_cache import ExplanationCache
EXPLANATION_MAX_OUTPUT_TOKENS = 1500

CODE_FENCE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.DOTALL)


class ExplanationFormatError(Exception):
    """The model's reply couldn't be read as a valid explanation."""


@dataclass(frozen=True)
class ExplanationResult:
    content: ExplanationContent
    model: str
    prompt_version: str
    usage: LLMUsage


def parse_explanation(reply_text: str) -> ExplanationContent:
    cleaned = reply_text.strip()
    fenced = CODE_FENCE.match(cleaned)
    if fenced:
        cleaned = fenced.group(1)

    try:
        return ExplanationContent.model_validate_json(cleaned)
    except ValidationError as error:
        raise ExplanationFormatError(
            f"Reply didn't match the explanation format ({error.error_count()} problems)."
        ) from error


async def explain_issue(issue: Issue, provider: LLMProvider) -> ExplanationResult:
    request = LLMRequest(
        system=SYSTEM_PROMPT,
        user=build_user_message(issue),
        max_output_tokens=EXPLANATION_MAX_OUTPUT_TOKENS,
    )
    response = await provider.generate(request)
    content = parse_explanation(response.text)

    return ExplanationResult(
        content=content,
        model=response.model,
        prompt_version=PROMPT_VERSION,
        usage=response.usage,
    )


logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 2


async def generate_with_retry(
    issue: Issue,
    provider: LLMProvider,
    *,
    timeout_seconds: float,
    retry_delay_seconds: float,
) -> ExplanationResult:
    last_error = LLMProviderError("No attempt was made.")

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            async with asyncio.timeout(timeout_seconds):
                return await explain_issue(issue, provider)
        except TimeoutError:
            last_error = LLMProviderError(f"No reply within {timeout_seconds} seconds.")
        except LLMProviderError as error:
            last_error = error

        logger.warning(
            "Explanation attempt %d for issue %s failed: %s", attempt, issue.id, last_error
        )
        if attempt < MAX_ATTEMPTS:
            await asyncio.sleep(retry_delay_seconds)

    raise last_error


@dataclass(frozen=True)
class ExplanationOutcome:
    result: ExplanationResult
    from_cache: bool


async def get_explanation(
    issue: Issue,
    *,
    provider: LLMProvider,
    provider_name: str,
    cache: "ExplanationCache",
    timeout_seconds: float,
    retry_delay_seconds: float,
) -> ExplanationOutcome:

    key = ExplanationKey(issue_id=issue.id, prompt_version=PROMPT_VERSION, provider=provider_name)

    cached = cache.get(key)
    if cached is not None:
        return ExplanationOutcome(result=cached, from_cache=True)

    result = await generate_with_retry(
        issue,
        provider,
        timeout_seconds=timeout_seconds,
        retry_delay_seconds=retry_delay_seconds,
    )
    cache.put(key, result)
    logger.info(
        "Explained issue %s with %s: %d input and %d output tokens (estimated: %s)",
        issue.id,
        result.model,
        result.usage.input_tokens,
        result.usage.output_tokens,
        result.usage.estimated,
    )
    return ExplanationOutcome(result=result, from_cache=False)
