import pytest

from app.gemini_client import ErrorKind, GeminiError
from app.schemas import Label, Verdict
from app.verification import Passage, build_prompt, verify_claim
from tests.fakes import FakeLLM

PASSAGES = [
    Passage(0, "Policy", "Refunds are accepted within 30 days."),
    Passage(1, "", "The battery lasts ten hours."),
]


def verdict(quote, label=Label.SUPPORTED):
    return Verdict(label=label, evidence_quote=quote, explanation="Because.")


async def test_real_quote_is_verified_and_attributed():
    llm = FakeLLM({Verdict: verdict("the battery lasts ten hours")})
    result, _ = await verify_claim(llm, "Battery: 10h", PASSAGES)
    assert result.quote_verified
    assert result.source_index == 1


@pytest.mark.parametrize("quote", ["The battery lasts twelve hours.", ""])
async def test_invented_or_empty_quote_is_flagged(quote):
    llm = FakeLLM({Verdict: verdict(quote)})
    result, _ = await verify_claim(llm, "x", PASSAGES)
    assert not result.quote_verified
    assert result.source_index is None


async def test_errors_propagate():
    llm = FakeLLM({Verdict: GeminiError(ErrorKind.RATE_LIMITED)})
    with pytest.raises(GeminiError):
        await verify_claim(llm, "x", PASSAGES)


def test_prompt_labels_untitled_sources():
    prompt = build_prompt("c", PASSAGES)
    assert 'source="Policy"' in prompt and 'source="Source 2"' in prompt


def test_schema_allows_only_three_labels():
    schema = Verdict.model_json_schema()
    assert schema["$defs"]["Label"]["enum"] == [
        "supported", "partially_supported", "unsupported",
    ]  # fmt: skip
    assert list(schema["properties"])[-1] == "label"
