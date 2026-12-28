"""Split source text into overlapping, sentence-aligned chunks."""

import re
from dataclasses import dataclass

_SENTENCE_END = re.compile(r"(?<=[.!?])[\"')\]]*\s+(?=[\"'(\[]*[A-Z0-9])|\n+")


@dataclass(frozen=True)
class Chunk:
    source_index: int
    text: str


def split_sentences(text: str) -> list[str]:
    """Good enough for retrieval. A wrong split on "Dr. Rao" only moves a chunk boundary."""
    return [s.strip() for s in _SENTENCE_END.split(text) if s and s.strip()]


def _word_count(text: str) -> int:
    return len(text.split())


def _split_long_sentence(sentence: str, max_words: int) -> list[str]:
    words = sentence.split()
    return [" ".join(words[i : i + max_words]) for i in range(0, len(words), max_words)]


def chunk_text(
    text: str, source_index: int = 0, max_words: int = 150, overlap_words: int = 30
) -> list[Chunk]:
    """Pack whole sentences into chunks of at most `max_words`.

    Each chunk starts with the last sentences of the previous one, up to `overlap_words`,
    so a fact that spans two sentences is not lost at a boundary.
    """
    if max_words <= 0:
        raise ValueError("max_words must be positive")
    if not 0 <= overlap_words < max_words:
        raise ValueError("overlap_words must be between 0 and max_words")

    pieces = [p for s in split_sentences(text) for p in _split_long_sentence(s, max_words)]
    chunks: list[Chunk] = []
    current: list[str] = []
    size = 0
    for piece in pieces:
        n = _word_count(piece)
        if current and size + n > max_words:
            chunks.append(Chunk(source_index, " ".join(current)))
            current = _tail(current, min(overlap_words, max_words - n))
            size = sum(map(_word_count, current))
        current.append(piece)
        size += n
    if current:
        chunks.append(Chunk(source_index, " ".join(current)))
    return chunks


def _tail(pieces: list[str], max_words: int) -> list[str]:
    tail: list[str] = []
    size = 0
    for piece in reversed(pieces):
        size += _word_count(piece)
        if size > max_words:
            break
        tail.insert(0, piece)
    return tail
