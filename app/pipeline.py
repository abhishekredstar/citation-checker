"""Runs the full check: extract, retrieve, verify, score."""

import asyncio
import time
from collections import Counter
from dataclasses import dataclass

from app.chunking import chunk_text
from app.config import Settings
from app.extraction import extract_claims
from app.gemini_client import LLMClient, Usage
from app.retrieval import ChunkIndex
from app.schemas import CheckResponse, ClaimResult, Label, Meta, Score
from app.verification import Passage, VerifiedClaim, verify_claim


@dataclass(frozen=True)
class Document:
    """A source whose text is ready to use. URLs are already fetched."""

    title: str
    text: str


async def build_index(
    client: LLMClient, documents: list[Document], settings: Settings
) -> tuple[ChunkIndex, Usage]:
    chunks = [
        chunk
        for i, doc in enumerate(documents)
        for chunk in chunk_text(doc.text, i, settings.chunk_words, settings.chunk_overlap_words)
    ]
    return await ChunkIndex.build(client, chunks, [d.title for d in documents], settings.top_k)


async def verify_claims(
    client: LLMClient,
    claims: list[str],
    documents: list[Document],
    index: ChunkIndex,
    settings: Settings,
) -> tuple[list[VerifiedClaim], Usage]:
    """Retrieve passages for each claim and verify the claims concurrently."""
    hits, usage = await index.search(client, claims, settings.top_k)
    async with asyncio.TaskGroup() as group:
        tasks = [
            group.create_task(
                verify_claim(
                    client,
                    claim,
                    [
                        Passage(c.source_index, documents[c.source_index].title, c.text)
                        for c in chunks
                    ],
                )
            )
            for claim, chunks in zip(claims, hits, strict=True)
        ]
    results = [t.result() for t in tasks]
    return [r for r, _ in results], sum((u for _, u in results), usage)


async def check_answer(
    client: LLMClient, answer: str, documents: list[Document], settings: Settings
) -> CheckResponse:
    started = time.perf_counter()
    try:
        # Extraction does not depend on the index, so run both at once. If either fails, or
        # any single verification does, the group cancels the rest and saves the quota.
        async with asyncio.TaskGroup() as group:
            extraction = group.create_task(extract_claims(client, answer, settings.max_claims))
            indexing = group.create_task(build_index(client, documents, settings))
        claims, truncated, extract_usage = extraction.result()
        index, index_usage = indexing.result()
        verdicts, verify_usage = await verify_claims(
            client, [c.text for c in claims], documents, index, settings
        )
    except* Exception as group_error:
        raise _first_error(group_error) from group_error

    usage = extract_usage + index_usage + verify_usage
    warnings = (
        [f"Only the first {settings.max_claims} claims were checked."] if truncated else []
    )
    counts = Counter(v.label for v in verdicts)
    return CheckResponse(
        score=Score(
            supported=counts[Label.SUPPORTED],
            partially_supported=counts[Label.PARTIAL],
            unsupported=counts[Label.UNSUPPORTED],
            total=len(verdicts),
        ),
        claims=[
            ClaimResult(
                id=i,
                text=claim.text,
                start=claim.start,
                end=claim.end,
                label=v.label,
                evidence_quote=v.evidence_quote,
                quote_verified=v.quote_verified,
                source_index=v.source_index,
                explanation=v.explanation,
            )
            for i, (claim, v) in enumerate(zip(claims, verdicts, strict=True), start=1)
        ],
        source_titles=[d.title or f"Source {i}" for i, d in enumerate(documents, start=1)],
        meta=Meta(
            latency_ms=round((time.perf_counter() - started) * 1000),
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            embedding_tokens=usage.embedding_tokens,
            cost_usd=usage.cost_usd(settings),
            warnings=warnings,
        ),
    )


def _first_error(error: BaseException) -> BaseException:
    while isinstance(error, BaseExceptionGroup):
        error = error.exceptions[0]
    return error
