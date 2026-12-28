import json
from collections import Counter

import pytest

from app.config import Settings
from app.schemas import Label, Verdict
from scripts.metrics import (
    INVALID,
    accuracy,
    confusion_matrix,
    per_label,
    percentile,
    wilson_interval,
)
from scripts.run_eval import (
    DATASETS,
    Pacer,
    load_dataset,
    parse_free_text_label,
    report,
    run_variant,
    summarise,
)
from scripts.sync_review import ticked_ids
from tests.fakes import FakeLLM

S, P, U = "supported", "partially_supported", "unsupported"


def test_metrics_match_hand_calculation():
    truth = [S, S, S, P, P, U]
    predicted = [S, S, P, P, U, INVALID]
    scores = per_label(confusion_matrix(truth, predicted))
    assert accuracy(truth, predicted) == pytest.approx(0.5)
    assert scores[S] == pytest.approx({"precision": 1, "recall": 2 / 3, "f1": 0.8, "count": 3})
    assert scores[P]["precision"] == pytest.approx(0.5)
    assert scores[U] == {"precision": 0, "recall": 0, "f1": 0, "count": 1}


def test_wilson_interval_known_value():
    assert wilson_interval(0.8, 100) == pytest.approx((0.711, 0.867), abs=0.001)


def test_percentile():
    assert percentile([float(i) for i in range(1, 101)], 95) == 95
    assert percentile([3.0], 95) == 3


@pytest.mark.parametrize(
    ("text", "label"),
    [
        ("The claim is **supported**.", S),
        ("Partially supported: the date is missing.", P),
        ("It looks supported at first, but it is not supported.", U),
        ("**Answer:** Unsupported", U),
        ("partially_supported", P),
        ("I cannot tell.", INVALID),
    ],
)
def test_parse_free_text_label(text, label):
    assert parse_free_text_label(text) == label


@pytest.mark.parametrize(("name", "counts"), [("test", (40, 30, 30)), ("dev", (8, 6, 6))])
def test_dataset_is_well_formed(name, counts):
    items = load_dataset(DATASETS[name])
    labels = Counter(i["label"] for i in items)
    assert (labels[S], labels[P], labels[U]) == counts
    assert len({i["id"] for i in items}) == len({i["claim"] for i in items}) == len(items)
    assert all(i["sources"] and i["rationale"] for i in items)


def test_dev_and_test_share_no_sources():
    test, dev = (
        {s["title"] for i in load_dataset(DATASETS[n]) for s in i["sources"]}
        for n in ("test", "dev")
    )
    assert not test & dev


def test_ticked_ids():
    assert ticked_ids("- [x] **001** a\n- [ ] **002** b\n- [X] **003** c") == {"001", "003"}


async def test_eval_loop_end_to_end(tmp_path):
    items = load_dataset(DATASETS["dev"])[:4]
    verdict = Verdict(label=Label.SUPPORTED, evidence_quote="", explanation="x")
    settings, llm = Settings(_env_file=None), FakeLLM({Verdict: verdict})
    path = tmp_path / "full.jsonl"
    rows, indexes = await run_variant("full", items, llm, settings, Pacer(None), 2, path, {})
    summary = summarise(rows, indexes, settings)
    assert summary["accuracy"] == 1
    assert len(indexes.latencies) == 1  # all four items share one source
    assert summary["tokens"]["embedding"] > 4
    assert len(path.read_text().splitlines()) == 4
    meta = {"model": "m", "thinking_level": "t", "n": 4, "reviewed": 0, "date": "d",
            "inr_per_usd": 90}  # fmt: skip
    assert "100.0%" in report({"full": summary}, meta)
    json.dumps(summary)
