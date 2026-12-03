import pytest

from app.providers.base import LLMProviderError, LLMRequest
from app.providers.factory import UnknownProviderError, create_llm_provider
from app.providers.mock import DEFAULT_REPLY, MockLLMProvider

REQUEST = LLMRequest(system="You explain accessibility issues", user="Explain image-alt.")


@pytest.mark.anyio
async def test_mock_says_it_is_a_mock():
    response = await MockLLMProvider().generate(REQUEST)

    assert response.model == "mock"
    assert response.usage.estimated is True
    assert response.text == DEFAULT_REPLY


@pytest.mark.anyio
async def test_scripted_replies_come_back_in_order_then_the_default():
    provider = MockLLMProvider(replies=["first", "second"])

    texts = [(await provider.generate(REQUEST)).text for _ in range(3)]

    assert texts == ["first", "second", DEFAULT_REPLY]


@pytest.mark.anyio
async def test_scripted_error_is_raised():
    provider = MockLLMProvider(replies=[LLMProviderError("timed out")])

    with pytest.raises(LLMProviderError, match="timed out"):
        await provider.generate(REQUEST)


@pytest.mark.anyio
async def test_mock_records_what_was_sent():
    provider = MockLLMProvider()

    await provider.generate(REQUEST)

    assert provider.requests == [REQUEST]


@pytest.mark.anyio
async def test_usage_grows_with_the_amount_of_text():
    provider = MockLLMProvider(replies=["short", "a much longer reply " * 20])

    short = await provider.generate(REQUEST)
    long = await provider.generate(REQUEST)

    assert long.usage.output_tokens > short.usage.output_tokens


def test_factory_creates_the_mock():
    assert isinstance(create_llm_provider("mock"), MockLLMProvider)


def test_factory_rejects_unknown_names_and_lists_the_options():
    with pytest.raises(UnknownProviderError, match="Available: mock"):
        create_llm_provider("mok")
