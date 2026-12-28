from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import BaseModel

from app.config import Settings
from app.gemini_client import ErrorKind, GeminiClient, GeminiError, Usage, parse_json


class Item(BaseModel):
    name: str


class StatusError(Exception):
    def __init__(self, status_code, message=""):
        super().__init__(message)
        self.status_code = status_code


def interaction(text):
    usage = SimpleNamespace(total_input_tokens=10, total_output_tokens=5, total_thought_tokens=2)
    return SimpleNamespace(output_text=text, usage=usage)


def make_client(*, create=None, embed=None):
    settings = Settings(_env_file=None, gemini_api_key="test", backoff_base_s=0, max_attempts=3)
    sdk = SimpleNamespace(
        aio=SimpleNamespace(
            interactions=SimpleNamespace(create=create),
            models=SimpleNamespace(embed_content=embed),
        )
    )
    return GeminiClient(settings, client=sdk)


def test_parse_json_valid_and_fenced():
    assert parse_json('{"name": "a"}', Item).name == "a"
    assert parse_json('```json\n{"name": "a"}\n```', Item).name == "a"


@pytest.mark.parametrize("bad", ["", "not json", '{"name": ', '{"other": 1}', "[]"])
def test_parse_json_invalid_raises_one_error_type(bad):
    with pytest.raises(GeminiError) as err:
        parse_json(bad, Item)
    assert err.value.kind is ErrorKind.BAD_RESPONSE


async def test_retries_then_succeeds_and_counts_thinking_as_output():
    replies = [StatusError(503), StatusError(429), interaction('{"name":"x"}')]
    create = AsyncMock(side_effect=replies)
    item, usage = await make_client(create=create).generate_json("p", "s", Item)
    assert item.name == "x"
    assert usage == Usage(input_tokens=10, output_tokens=7)
    assert create.await_count == 3


async def test_requests_are_not_stored():
    create = AsyncMock(return_value=interaction("hi"))
    await make_client(create=create).generate_text("p", "s")
    assert create.await_args.kwargs["store"] is False


async def test_malformed_json_is_retried():
    create = AsyncMock(side_effect=[interaction('{"na'), interaction('{"name":"x"}')])
    item, _ = await make_client(create=create).generate_json("p", "s", Item)
    assert item.name == "x"


@pytest.mark.parametrize(
    ("exc", "kind", "calls"),
    [
        (StatusError(429), ErrorKind.RATE_LIMITED, 3),
        (StatusError(500), ErrorKind.UNAVAILABLE, 3),
        (TimeoutError(), ErrorKind.UNAVAILABLE, 3),
        (StatusError(400, "API key not valid"), ErrorKind.AUTH, 1),
        (StatusError(403), ErrorKind.AUTH, 1),
        (StatusError(400, "bad field"), ErrorKind.BAD_REQUEST, 1),
    ],
)
async def test_error_classification(exc, kind, calls):
    create = AsyncMock(side_effect=exc)
    with pytest.raises(GeminiError) as err:
        await make_client(create=create).generate_text("p", "s")
    assert err.value.kind is kind
    assert create.await_count == calls


async def test_embed_sends_one_content_per_text():
    response = SimpleNamespace(
        embeddings=[SimpleNamespace(values=[1.0]), SimpleNamespace(values=[2.0])],
        usage_metadata=SimpleNamespace(prompt_token_count=9),
    )
    embed = AsyncMock(return_value=response)
    vectors, usage = await make_client(embed=embed).embed(["a", "b"])
    assert vectors == [[1.0], [2.0]]
    assert usage.embedding_tokens == 9
    assert len(embed.await_args.kwargs["contents"]) == 2


async def test_embed_count_mismatch_is_an_error():
    response = SimpleNamespace(embeddings=[SimpleNamespace(values=[1.0])], usage_metadata=None)
    with pytest.raises(GeminiError):
        await make_client(embed=AsyncMock(return_value=response)).embed(["a", "b"])


def test_missing_key_gives_auth_error():
    with pytest.raises(GeminiError) as err:
        GeminiClient(Settings(_env_file=None, gemini_api_key=""))
    assert err.value.kind is ErrorKind.AUTH


def test_key_is_masked_in_repr():
    assert "sekret" not in repr(Settings(_env_file=None, gemini_api_key="sekret"))


def test_cost_uses_configured_prices():
    s = Settings(_env_file=None, llm_input_price=1, llm_output_price=2, embedding_price=3)
    assert Usage(1_000_000, 1_000_000, 1_000_000).cost_usd(s) == pytest.approx(6)
