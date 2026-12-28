"""The saved demo results must stay in step with the example texts."""

import json

import pytest

from app.config import Settings
from app.main import STATIC_DIR
from app.schemas import CheckResponse
from app.text_match import contains_quote

EXAMPLES = json.loads((STATIC_DIR / "examples.json").read_text())


def test_twenty_unique_examples_from_easy_to_hard():
    assert len({e["title"] for e in EXAMPLES}) == len({e["answer"] for e in EXAMPLES}) == 20
    order = ["Easy", "Medium", "Hard"]
    levels = [order.index(e["level"]) for e in EXAMPLES]
    assert levels == sorted(levels)


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda e: e["title"])
def test_saved_result_matches_its_text(example):
    settings = Settings(_env_file=None)
    texts = [s["content"] for s in example["sources"]]
    # The page trims text before comparing it, so stray spaces would hide the saved result.
    assert all(t == t.strip() for t in [example["answer"], *texts])
    assert len(example["answer"]) <= settings.max_answer_chars
    assert sum(map(len, texts)) <= settings.max_source_chars

    result = CheckResponse.model_validate(example["result"])
    assert result.score.total == len(result.claims) > 0
    for claim in result.claims:
        assert 0 <= claim.start < claim.end <= len(example["answer"])
        if claim.quote_verified:
            assert contains_quote(claim.evidence_quote, texts[claim.source_index])
