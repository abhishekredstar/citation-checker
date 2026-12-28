import pytest

from app.config import Settings
from app.gemini_client import ErrorKind, GeminiError
from app.pipeline import Document, check_answer
from app.schemas import ExtractedClaim, ExtractionResult, Label, Verdict
from tests.fakes import FakeLLM

SETTINGS = Settings(_env_file=None, chunk_words=8, chunk_overlap_words=0, top_k=1)
ANSWER = "Refund takes 30 days. The battery lasts two days."
DOCS = [
    Document("Policy", "A refund is accepted within 30 days."),
    Document("Specs", "The battery lasts ten hours."),
]


def judge(prompt):
    if "refund" in prompt.split("<claim>")[1].lower():
        return Verdict(
            label=Label.SUPPORTED, evidence_quote="within 30 days", explanation="Stated."
        )
    return Verdict(
        label=Label.UNSUPPORTED, evidence_quote="lasts ten hours", explanation="Contradicted."
    )


def fake(verdict=judge):
    claims = [
        ExtractedClaim(text="Refund takes 30 days.", answer_span="Refund takes 30 days"),
        ExtractedClaim(text="The battery lasts two days.", answer_span="battery lasts two days"),
    ]
    return FakeLLM({ExtractionResult: ExtractionResult(claims=claims), Verdict: verdict})


async def test_end_to_end():
    llm = fake()
    result = await check_answer(llm, ANSWER, DOCS, SETTINGS)
    assert result.score.model_dump() == {
        "supported": 1, "partially_supported": 0, "unsupported": 1, "total": 2,
    }  # fmt: skip
    assert [c.source_index for c in result.claims] == [0, 1]
    assert all(c.quote_verified for c in result.claims)
    assert ANSWER[result.claims[1].start : result.claims[1].end] == "battery lasts two days"
    assert result.meta.input_tokens == 300  # one extraction + two verifications
    assert result.meta.cost_usd > 0


async def test_each_claim_sees_only_its_retrieved_passage():
    llm = fake()
    await check_answer(llm, ANSWER, DOCS, SETTINGS)
    refund_prompt = next(p for p in llm.json_prompts if "<claim>\nRefund" in p)
    assert "30 days" in refund_prompt and "ten hours" not in refund_prompt


async def test_answer_without_claims():
    llm = FakeLLM({ExtractionResult: ExtractionResult(claims=[])})
    result = await check_answer(llm, "Hello!", DOCS, SETTINGS)
    assert result.score.total == 0 and result.claims == []


async def test_failure_surfaces_as_a_plain_gemini_error():
    with pytest.raises(GeminiError) as err:
        await check_answer(fake(GeminiError(ErrorKind.RATE_LIMITED)), ANSWER, DOCS, SETTINGS)
    assert err.value.kind is ErrorKind.RATE_LIMITED
