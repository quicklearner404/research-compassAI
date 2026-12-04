import asyncio

import pytest

from backend.llm.client import MockChat, provider_settings


@pytest.mark.parametrize("provider,host", [
    ("groq", "api.groq.com"),
    ("huggingface", "router.huggingface.co"),
    ("ollama", "localhost:11434"),
])
def test_provider_settings(provider, host):
    assert host in provider_settings(provider).base_url


def test_unknown_provider():
    with pytest.raises(ValueError):
        provider_settings("nope")


def test_mock_streams_the_whole_text():
    async def collect():
        return "".join([c async for c in MockChat("one two three").stream("s", "u")])

    assert asyncio.run(collect()).split() == ["one", "two", "three"]
