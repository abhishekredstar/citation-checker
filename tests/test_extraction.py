import pytest

from app.extraction import extract_claims
from app.schemas import ExtractedClaim, ExtractionResult
from app.text_match import contains_quote, find_span
from tests.fakes import FakeLLM

ANSWER = "The Aria weighs 4.5 kg. It ships in June, and the \u201cPro\u201d costs more."


def llm(*pairs):
    claims = [ExtractedClaim(text=t, answer_span=s) for t, s in pairs]
    return FakeLLM({ExtractionResult: ExtractionResult(claims=claims)})


async def extract(*pairs, cap=15):
    claims, truncated, _ = await extract_claims(llm(*pairs), ANSWER, cap)
    return claims, truncated


async def test_span_maps_back_to_answer():
    claims, _ = await extract(("The Aria ships in June.", "It ships in June"))
    assert ANSWER[claims[0].start : claims[0].end] == "It ships in June"


async def test_misquoted_span_falls_back_to_closest_sentence():
    claims, _ = await extract(("The Aria weighs 4.5 kg.", "weight of the Aria: 4.5kg"))
    assert ANSWER[claims[0].start : claims[0].end] == "The Aria weighs 4.5 kg."


async def test_cap_and_truncation_flag():
    pairs = [(f"Claim {i}", "It ships") for i in range(4)]
    claims, truncated = await extract(*pairs, cap=3)
    assert [c.text for c in claims] == ["Claim 0", "Claim 1", "Claim 2"]
    assert truncated
    assert (await extract(*pairs, cap=4))[1] is False


async def test_blank_and_duplicate_claims_are_dropped():
    claims, _ = await extract(("A", "It"), (" ", "It"), ("a", "It"), ("B", "It"))
    assert [c.text for c in claims] == ["A", "B"]


async def test_no_claims():
    assert await extract() == ([], False)


@pytest.mark.parametrize(
    ("needle", "found"),
    [
        ('the "Pro" costs', "the \u201cPro\u201d costs"),
        ("IT  ships\nin", "It ships in"),
        ("not there", None),
        ("", None),
    ],
)
def test_find_span(needle, found):
    span = find_span(needle, ANSWER)
    assert (ANSWER[slice(*span)] if span else None) == found


def test_contains_quote_handles_ellipsis_but_not_invention():
    assert contains_quote("The Aria weighs ... in June", ANSWER)
    assert not contains_quote("The Aria weighs ... in July", ANSWER)
    assert not contains_quote("", ANSWER)
