from app.chunking import Chunk
from app.retrieval import ChunkIndex
from tests.fakes import FakeLLM

CHUNKS = [
    Chunk(0, "The refund window is 30 days."),
    Chunk(0, "The battery lasts ten hours."),
    Chunk(1, "The price is 40 euros."),
    Chunk(1, "Berlin has rain in May."),
]


async def build(llm, top_k):
    index, usage = await ChunkIndex.build(llm, CHUNKS, ["Policy", "Facts"], top_k)
    return index, usage


async def test_most_similar_chunk_comes_first():
    llm = FakeLLM()
    index, _ = await build(llm, 2)
    results, _ = await index.search(llm, ["battery life", "price in euros"], 2)
    assert results[0][0] == CHUNKS[1]
    assert results[1][0] == CHUNKS[2]
    assert all(len(r) == 2 for r in results)


async def test_queries_and_documents_use_documented_prefixes():
    llm = FakeLLM()
    index, _ = await build(llm, 1)
    await index.search(llm, ["refund"], 1)
    assert llm.embedded[0].startswith("title: Policy | text: ")
    assert llm.embedded[-1] == "task: fact checking | query: refund"


async def test_small_sources_skip_embeddings():
    llm = FakeLLM()
    index, usage = await build(llm, 4)
    results, _ = await index.search(llm, ["anything"], 4)
    assert results == [CHUNKS]
    assert llm.embedded == []
    assert usage.embedding_tokens == 0


async def test_no_claims():
    llm = FakeLLM()
    index, _ = await build(llm, 1)
    assert (await index.search(llm, [], 1))[0] == []


async def test_large_inputs_are_batched_in_order():
    llm = FakeLLM()
    chunks = [Chunk(0, "filler")] * 120 + [Chunk(0, "warranty")]
    index, usage = await ChunkIndex.build(llm, chunks, ["t"], 1)
    results, _ = await index.search(llm, ["warranty"], 1)
    assert results[0][0].text == "warranty"
    assert usage.embedding_tokens == 121
