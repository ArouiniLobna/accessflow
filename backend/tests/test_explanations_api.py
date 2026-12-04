import asyncio
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from app.api.dependencies import get_explanation_cache, get_llm_provider
from app.core.config import Settings, get_settings
from app.main import app
from app.providers.base import LLMProviderError, LLMRequest, LLMResponse
from app.providers.mock import MockLLMProvider
from app.schemas.audit import Issue
from app.schemas.explanation import ExplanationContent
from app.services.explanation_cache import ExplanationCache


@pytest.fixture(autouse=True)
def isolated_dependencies() -> Iterator[None]:
    cache = ExplanationCache()
    app.dependency_overrides[get_explanation_cache] = lambda: cache
    app.dependency_overrides[get_settings] = lambda: Settings(llm_retry_delay_seconds=0)
    yield
    app.dependency_overrides.clear()


def use_provider(provider: object) -> None:
    app.dependency_overrides[get_llm_provider] = lambda: provider


def explain(client: TestClient, issue_id: str) -> Response:
    return client.post(f"/api/v1/issues/{issue_id}/explanation")


class SlowProvider:
    async def generate(self, request: LLMRequest) -> LLMResponse:
        await asyncio.sleep(10)
        raise AssertionError("A timeout should have stopped this call.")


def test_returns_a_validated_and_labelled_explanation(
    client: TestClient, sample_issue: Issue, valid_explanation: ExplanationContent
) -> None:
    use_provider(MockLLMProvider(replies=[valid_explanation.model_dump_json()]))

    response = explain(client, sample_issue.id)

    assert response.status_code == 200
    body = response.json()
    assert body["content"]["summary"] == valid_explanation.summary
    assert body["is_mock"] is True
    assert body["from_cache"] is False


def test_second_request_comes_from_the_cache(
    client: TestClient, sample_issue: Issue, valid_explanation: ExplanationContent
) -> None:
    provider = MockLLMProvider(replies=[valid_explanation.model_dump_json()])
    use_provider(provider)

    explain(client, sample_issue.id)
    second = explain(client, sample_issue.id)

    assert second.json()["from_cache"] is True
    assert len(provider.requests) == 1


def test_unknown_issue_is_404_and_costs_nothing(client: TestClient) -> None:
    provider = MockLLMProvider()
    use_provider(provider)

    response = explain(client, "does-not-exist")

    assert response.status_code == 404
    assert provider.requests == []


def test_retries_once_after_a_provider_error(
    client: TestClient, sample_issue: Issue, valid_explanation: ExplanationContent
) -> None:
    provider = MockLLMProvider(
        replies=[LLMProviderError("busy"), valid_explanation.model_dump_json()]
    )
    use_provider(provider)

    response = explain(client, sample_issue.id)

    assert response.status_code == 200
    assert len(provider.requests) == 2


def test_gives_up_with_503_after_two_provider_errors(
    client: TestClient, sample_issue: Issue
) -> None:
    provider = MockLLMProvider(replies=[LLMProviderError("down"), LLMProviderError("down")])
    use_provider(provider)

    response = explain(client, sample_issue.id)

    assert response.status_code == 503
    assert "try again" in response.json()["detail"]
    assert len(provider.requests) == 2


def test_unusable_answer_is_502_without_a_retry_or_leaking_it(
    client: TestClient, sample_issue: Issue
) -> None:
    provider = MockLLMProvider(replies=["SECRET-MODEL-TEXT, not JSON"])
    use_provider(provider)

    response = explain(client, sample_issue.id)

    assert response.status_code == 502
    assert len(provider.requests) == 1
    assert "SECRET-MODEL-TEXT" not in response.text


def test_slow_provider_times_out_with_503(client: TestClient, sample_issue: Issue) -> None:
    use_provider(SlowProvider())
    app.dependency_overrides[get_settings] = lambda: Settings(
        llm_timeout_seconds=0.05, llm_retry_delay_seconds=0
    )

    response = explain(client, sample_issue.id)

    assert response.status_code == 503


def test_running_app_gives_an_honest_demo_answer(client: TestClient, sample_issue: Issue) -> None:
    response = explain(client, sample_issue.id)

    assert response.status_code == 200
    body = response.json()
    assert body["is_mock"] is True
    assert "demo" in body["content"]["summary"].lower()
    assert body["content"]["code_example"] is None
