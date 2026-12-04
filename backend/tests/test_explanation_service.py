import json

import pytest

from app.prompts.explanation import PROMPT_VERSION
from app.providers.base import LLMProviderError
from app.providers.mock import MockLLMProvider
from app.schemas.audit import Issue
from app.schemas.explanation import ExplanationContent
from app.services.explanations import (
    EXPLANATION_MAX_OUTPUT_TOKENS,
    ExplanationFormatError,
    explain_issue,
    parse_explanation,
)


def test_valid_reply_is_accepted(valid_explanation: ExplanationContent):
    assert parse_explanation(valid_explanation.model_dump_json()) == valid_explanation


def test_reply_wrapped_in_a_code_fence_is_accepted(valid_explanation: ExplanationContent):
    fenced = f"```json\n{valid_explanation.model_dump_json(indent=2)}\n```"

    assert parse_explanation(fenced) == valid_explanation


def test_extra_fields_are_ignored(valid_explanation: ExplanationContent):
    reply = json.dumps({**valid_explanation.model_dump(), "confidence": "high"})

    assert parse_explanation(reply) == valid_explanation


@pytest.mark.parametrize(
    "reply",
    [
        "Sorry, I can't help with that.",
        '{"summary": "Missing alt text."',
        '{"summary": "Missing alt text."}',
    ],
    ids=["not json", "broken json", "missing fields"],
)
def test_unusable_replies_are_rejected(reply: str):
    with pytest.raises(ExplanationFormatError):
        parse_explanation(reply)


def test_reply_without_manual_checks_is_rejected(valid_explanation: ExplanationContent):
    reply = json.dumps({**valid_explanation.model_dump(), "manual_checks": []})

    with pytest.raises(ExplanationFormatError):
        parse_explanation(reply)


def test_reply_without_a_code_example_is_accepted(valid_explanation: ExplanationContent):
    reply = json.dumps({**valid_explanation.model_dump(), "code_example": None})

    assert parse_explanation(reply).code_example is None


@pytest.mark.anyio
async def test_explain_issue_returns_validated_content_and_metadata(
    sample_issue: Issue, valid_explanation: ExplanationContent
):
    provider = MockLLMProvider(replies=[valid_explanation.model_dump_json()])

    result = await explain_issue(sample_issue, provider)

    assert result.content == valid_explanation
    assert result.model == "mock"
    assert result.prompt_version == PROMPT_VERSION
    assert result.usage.estimated is True


@pytest.mark.anyio
async def test_explain_issue_sends_the_brief_and_the_token_cap(
    sample_issue: Issue, valid_explanation: ExplanationContent
):
    provider = MockLLMProvider(replies=[valid_explanation.model_dump_json()])

    await explain_issue(sample_issue, provider)

    sent = provider.requests[0]
    assert "<issue_data>" in sent.user
    assert sent.max_output_tokens == EXPLANATION_MAX_OUTPUT_TOKENS


@pytest.mark.anyio
async def test_unusable_reply_raises_a_format_error(sample_issue: Issue):
    provider = MockLLMProvider(replies=["I think the image needs alt text."])

    with pytest.raises(ExplanationFormatError):
        await explain_issue(sample_issue, provider)


@pytest.mark.anyio
async def test_provider_errors_are_passed_on(sample_issue: Issue):
    provider = MockLLMProvider(replies=[LLMProviderError("timed out")])

    with pytest.raises(LLMProviderError):
        await explain_issue(sample_issue, provider)
