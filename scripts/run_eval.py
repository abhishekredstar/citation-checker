"""Evaluate the checker on a labelled set and compare pipeline versions.

    python -m scripts.run_eval                          # all versions, 100-item test set
    python -m scripts.run_eval --set dev                # 20-item dev set, for tuning prompts
    python -m scripts.run_eval --variants full --rpm 15 # one version, on a small quota
    python -m scripts.run_eval --resume                 # keep finished items, run the rest

Versions:
    baseline   one plain prompt with the whole source and a free-text reply
    no_retrieval   the real verification prompt and JSON schema, with the whole source
    full       the production path: retrieval, then the same prompt and schema
"""

import argparse
import asyncio
import json
import re
import sys
import time
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

from app.config import Settings
from app.gemini_client import GeminiClient, GeminiError, LLMClient, Usage
from app.pipeline import Document, build_index, verify_claims
from app.verification import Passage, build_prompt, verify_claim
from scripts.metrics import (
    INVALID,
    LABELS,
    accuracy,
    confusion_matrix,
    per_label,
    percentile,
    wilson_interval,
)

ROOT = Path(__file__).parent.parent
DATASETS = {"test": ROOT / "data/eval_set.jsonl", "dev": ROOT / "data/dev_set.jsonl"}
VARIANTS = ["baseline", "no_retrieval", "full"]

BASELINE_SYSTEM = "You are a helpful assistant that checks facts against sources."
BASELINE_QUESTION = (
    "Is the claim supported, partially supported, or unsupported by the source text above? "
    "Explain briefly, then give your answer."
)


class Pacer:
    """Spaces out requests to stay under a requests-per-minute quota."""

    def __init__(self, rpm: float | None):
        self._gap = 60 / rpm if rpm else 0
        self._next = 0.0

    async def wait(self) -> None:
        now = time.monotonic()
        start = max(now, self._next)
        self._next = start + self._gap
        await asyncio.sleep(start - now)


def load_dataset(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def parse_free_text_label(text: str) -> str:
    """Read the last label mentioned, since the baseline answers in prose."""
    found = re.findall(
        r"partial(?:ly)?[\s_-]*support(?:ed)?|unsupported|not\s+supported|supported", text.lower()
    )
    if not found:
        return INVALID
    last = found[-1]
    if last.startswith("partial"):
        return "partially_supported"
    return "supported" if last == "supported" else "unsupported"


async def run_baseline(client: LLMClient, item: dict, documents: list[Document]):
    passages = [Passage(i, d.title, d.text) for i, d in enumerate(documents)]
    text, usage = await client.generate_text(
        f"{build_prompt(item['claim'], passages)}\n\n{BASELINE_QUESTION}", BASELINE_SYSTEM
    )
    return {"predicted": parse_free_text_label(text), "reply": text}, usage


async def run_no_retrieval(client: LLMClient, item: dict, documents: list[Document]):
    passages = [Passage(i, d.title, d.text) for i, d in enumerate(documents)]
    result, usage = await verify_claim(client, item["claim"], passages)
    return _structured(result), usage


def _structured(result) -> dict:
    return {
        "predicted": result.label.value,
        "evidence_quote": result.evidence_quote,
        "quote_verified": result.quote_verified,
        "explanation": result.explanation,
    }


class IndexPool:
    """One index per source set, as in a real check where many claims share the sources."""

    def __init__(self, client: LLMClient, settings: Settings, pacer: Pacer):
        self._client, self._settings, self._pacer = client, settings, pacer
        self._tasks: dict[tuple, asyncio.Task] = {}
        self.usage = Usage()
        self.latencies: list[float] = []

    async def get(self, documents: list[Document]):
        key = tuple(documents)
        if key not in self._tasks:
            self._tasks[key] = asyncio.create_task(self._build(documents))
        return await self._tasks[key]

    async def _build(self, documents: list[Document]):
        await self._pacer.wait()
        started = time.perf_counter()
        index, usage = await build_index(self._client, documents, self._settings)
        self.latencies.append(time.perf_counter() - started)
        self.usage += usage
        return index


async def run_variant(
    name: str,
    items: list[dict],
    client: LLMClient,
    settings: Settings,
    pacer: Pacer,
    concurrency: int,
    path: Path,
    done: dict[str, dict],
) -> tuple[list[dict], IndexPool]:
    indexes = IndexPool(client, settings, pacer)
    gate = asyncio.Semaphore(concurrency)
    rows = dict(done)

    async def run(item: dict) -> None:
        documents = [Document(s["title"], s["text"]) for s in item["sources"]]
        async with gate:
            index = await indexes.get(documents) if name == "full" else None
            await pacer.wait()
            started = time.perf_counter()
            if name == "baseline":
                output, usage = await run_baseline(client, item, documents)
            elif name == "no_retrieval":
                output, usage = await run_no_retrieval(client, item, documents)
            else:
                verified, usage = await verify_claims(
                    client, [item["claim"]], documents, index, settings
                )
                output = _structured(verified[0])
            latency = time.perf_counter() - started
        rows[item["id"]] = {
            "id": item["id"],
            "label": item["label"],
            "category": item["category"],
            **output,
            "latency_s": round(latency, 3),
            "input_tokens": usage.input_tokens,
            "output_tokens": usage.output_tokens,
            "embedding_tokens": usage.embedding_tokens,
        }
        with path.open("a") as f:
            f.write(json.dumps(rows[item["id"]], ensure_ascii=False) + "\n")
        print(f"\r{name}: {len(rows)}/{len(items)}", end="", file=sys.stderr, flush=True)

    outcomes = await asyncio.gather(*(run(i) for i in items if i["id"] not in done),
                                    return_exceptions=True)  # fmt: skip
    print(file=sys.stderr)
    failures = [o for o in outcomes if isinstance(o, BaseException)]
    if failures:
        # Never report metrics on a partial run: missing items would bias the numbers.
        for failure in failures:
            if not isinstance(failure, GeminiError):
                raise failure
        raise SystemExit(
            f"{name}: {len(failures)} items failed ({failures[0]}). "
            "Finished items are saved. Run again with --resume."
        )
    if name == "full":
        # After --resume, some indexes were not needed. Build them so their cost is still counted.
        for item in items:
            await indexes.get([Document(s["title"], s["text"]) for s in item["sources"]])
    return [rows[i["id"]] for i in items], indexes


def summarise(rows: list[dict], indexes: IndexPool, settings: Settings) -> dict:
    truth = [r["label"] for r in rows]
    predicted = [r["predicted"] for r in rows]
    matrix = confusion_matrix(truth, predicted)
    acc = accuracy(truth, predicted)
    latencies = [r["latency_s"] for r in rows]
    usage = sum(
        (Usage(r["input_tokens"], r["output_tokens"], r["embedding_tokens"]) for r in rows),
        indexes.usage,
    )
    by_category: dict[str, list[bool]] = defaultdict(list)
    for r in rows:
        by_category[r["category"]].append(r["label"] == r["predicted"])
    scores = per_label(matrix)
    summary = {
        "n": len(rows),
        "accuracy": acc,
        "accuracy_ci95": wilson_interval(acc, len(rows)),
        "macro_f1": sum(s["f1"] for s in scores.values()) / len(scores),
        "per_label": scores,
        "confusion_matrix": matrix,
        "accuracy_by_category": {k: sum(v) / len(v) for k, v in sorted(by_category.items())},
        "latency_s": {
            "mean": sum(latencies) / len(latencies),
            "p50": percentile(latencies, 50),
            "p95": percentile(latencies, 95),
        },
        "tokens": {
            "input": usage.input_tokens,
            "output": usage.output_tokens,
            "embedding": usage.embedding_tokens,
        },
        "cost_usd_per_1000_claims": usage.cost_usd(settings) / len(rows) * 1000,
    }
    if "quote_verified" in rows[0]:
        quoted = [r for r in rows if r["evidence_quote"]]
        summary["quotes_found_in_source"] = sum(r["quote_verified"] for r in quoted) / max(
            1, len(quoted)
        )
    if indexes.latencies:
        summary["index_build_s_mean"] = sum(indexes.latencies) / len(indexes.latencies)
    return summary


def report(results: dict[str, dict], meta: dict) -> str:
    names = list(results)
    inr = meta["inr_per_usd"]

    def row(title, fmt):
        return f"| {title} | " + " | ".join(fmt(results[n]) for n in names) + " |"

    lines = [
        f"Model `{meta['model']}`, thinking `{meta['thinking_level']}`, {meta['n']} items "
        f"({meta['reviewed']} reviewed by a person), run {meta['date']}.",
        "",
        "| | " + " | ".join(names) + " |",
        "|---|" + "---|" * len(names),
        row("Accuracy", lambda r: f"{r['accuracy']:.1%}"),
        row("95% interval", lambda r: "{:.0%} to {:.0%}".format(*r["accuracy_ci95"])),
        row("Macro F1", lambda r: f"{r['macro_f1']:.3f}"),
        row("Latency per claim, mean", lambda r: f"{r['latency_s']['mean']:.2f} s"),
        row("Latency per claim, p95", lambda r: f"{r['latency_s']['p95']:.2f} s"),
        row(
            "Cost per 1,000 claims",
            lambda r: (
                f"${r['cost_usd_per_1000_claims']:.2f} / ₹{r['cost_usd_per_1000_claims'] * inr:.0f}"
            ),
        ),
        "",
        "Precision / recall / F1 per label:",
        "",
        "| | " + " | ".join(names) + " |",
        "|---|" + "---|" * len(names),
    ]
    for label in LABELS:
        lines.append(
            row(
                label,
                lambda r, label=label: "{precision:.2f} / {recall:.2f} / {f1:.2f}".format(
                    **r["per_label"][label]
                ),
            )
        )
    lines += ["", "Accuracy by category:", "", "| | " + " | ".join(names) + " |"]
    lines.append("|---|" + "---|" * len(names))
    for category in results[names[0]]["accuracy_by_category"]:
        lines.append(row(category, lambda r, c=category: f"{r['accuracy_by_category'][c]:.0%}"))
    for name in names:
        columns = LABELS + ([INVALID] if name == "baseline" else [])
        lines += [
            "",
            f"Confusion matrix, {name} (rows: true label, columns: predicted):",
            "",
            "| | " + " | ".join(columns) + " |",
            "|---|" + "---|" * len(columns),
        ]
        for truth, counts in results[name]["confusion_matrix"].items():
            lines.append(f"| {truth} | " + " | ".join(str(counts[c]) for c in columns) + " |")
    return "\n".join(lines) + "\n"


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--set", choices=DATASETS, default="test")
    parser.add_argument("--variants", nargs="+", choices=VARIANTS, default=VARIANTS)
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--rpm", type=float, help="requests per minute, for small quotas")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--inr", type=float, default=90.0, help="rupees per US dollar")
    args = parser.parse_args()

    # The client's own concurrency gate must not add queueing time to the measured latency.
    settings = Settings(max_concurrency=args.concurrency * 2)
    client = GeminiClient(settings)
    items = load_dataset(DATASETS[args.set])
    out = ROOT / "results" / args.set
    out.mkdir(parents=True, exist_ok=True)
    pacer = Pacer(args.rpm)

    results = {}
    for name in args.variants:
        path = out / f"{name}.jsonl"
        done = {r["id"]: r for r in load_dataset(path)} if args.resume and path.exists() else {}
        if not done:
            path.write_text("")
        rows, indexes = await run_variant(
            name, items, client, settings, pacer, args.concurrency, path, done
        )
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        results[name] = summarise(rows, indexes, settings)

    meta = {
        "date": datetime.now(UTC).date().isoformat(),
        "model": settings.llm_model,
        "thinking_level": settings.thinking_level,
        "embedding_model": settings.embedding_model,
        "chunk_words": settings.chunk_words,
        "top_k": settings.top_k,
        "n": len(items),
        "reviewed": sum(i["reviewed"] for i in items),
        "inr_per_usd": args.inr,
    }
    (out / "metrics.json").write_text(json.dumps({"meta": meta, "results": results}, indent=2))
    text = report(results, meta)
    (out / "report.md").write_text(text)
    print(text)


if __name__ == "__main__":
    asyncio.run(main())
