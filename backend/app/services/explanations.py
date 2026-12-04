"""Ask a language model to explain an issue, and check the answer.

The reply is untrusted until it has been validated against
ExplanationContent. Provider errors (LLMProviderError) are passed on to the
caller unchanged; retries, timeouts and caching belong to the caller.
"""

import re
from dataclasses import dataclass

from pydantic import ValidationError

from app.prompts.explanation import PROMPT_VERSION, SYSTEM_PROMPT, build_user_message
from app.providers.base import LLMProvider, LLMRequest, LLMUsage
from app.schemas.audit import Issue
from app.schemas.explanation import ExplanationContent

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
