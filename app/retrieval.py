"""In-memory similarity search over source chunks using Gemini embeddings."""

import asyncio

import numpy as np

from app.chunking import Chunk
from app.gemini_client import LLMClient, Usage

EMBED_BATCH_SIZE = 50


# Prefixes documented for gemini-embedding-2, which has no task_type parameter:
# https://ai.google.dev/gemini-api/docs/embeddings#task-types-embeddings-2
def format_query(claim: str) -> str:
    return f"task: fact checking | query: {claim}"


def format_document(text: str, title: str = "") -> str:
    return f"title: {title or 'none'} | text: {text}"


def _normalise(vectors: list[list[float]]) -> np.ndarray:
    matrix = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    return matrix / np.where(norms == 0, 1, norms)


async def _embed_all(client: LLMClient, texts: list[str]) -> tuple[np.ndarray, Usage]:
    batches = [texts[i : i + EMBED_BATCH_SIZE] for i in range(0, len(texts), EMBED_BATCH_SIZE)]
    results = await asyncio.gather(*(client.embed(b) for b in batches))
    vectors = [v for batch, _ in results for v in batch]
    return _normalise(vectors), sum((u for _, u in results), Usage())


class ChunkIndex:
    """Chunks plus their unit-length embeddings, so a dot product is cosine similarity."""

    def __init__(self, chunks: list[Chunk], vectors: np.ndarray | None):
        self.chunks = chunks
        self._vectors = vectors

    @classmethod
    async def build(
        cls, client: LLMClient, chunks: list[Chunk], titles: list[str], top_k: int
    ) -> tuple["ChunkIndex", Usage]:
        # With top_k chunks or fewer, every chunk is returned anyway, so skip the API call.
        if len(chunks) <= top_k:
            return cls(chunks, None), Usage()
        texts = [format_document(c.text, titles[c.source_index]) for c in chunks]
        vectors, usage = await _embed_all(client, texts)
        return cls(chunks, vectors), usage

    async def search(
        self, client: LLMClient, claims: list[str], top_k: int
    ) -> tuple[list[list[Chunk]], Usage]:
        """Return the best `top_k` chunks for each claim, most similar first."""
        if not claims:
            return [], Usage()
        if self._vectors is None:
            return [list(self.chunks) for _ in claims], Usage()
        queries, usage = await _embed_all(client, [format_query(c) for c in claims])
        scores = queries @ self._vectors.T
        order = np.argsort(-scores, axis=1, kind="stable")[:, :top_k]
        return [[self.chunks[i] for i in row] for row in order], usage
