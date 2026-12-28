import pytest

from app.chunking import chunk_text, split_sentences


def sentences(n, words=10):
    return " ".join(f"S{i} " + "word " * (words - 2) + "end." for i in range(n))


def test_short_text_is_one_chunk():
    chunks = chunk_text("One sentence. Another one.", source_index=3)
    assert [c.text for c in chunks] == ["One sentence. Another one."]
    assert chunks[0].source_index == 3


@pytest.mark.parametrize("text", ["", "   ", "\n\n"])
def test_empty_text_gives_no_chunks(text):
    assert chunk_text(text) == []


def test_chunks_respect_max_words_and_keep_every_sentence():
    chunks = chunk_text(sentences(40), max_words=50, overlap_words=10)
    assert all(len(c.text.split()) <= 50 for c in chunks)
    joined = " ".join(c.text for c in chunks)
    assert all(f"S{i} " in joined for i in range(40))


def test_consecutive_chunks_overlap():
    first, second = chunk_text(sentences(8), max_words=50, overlap_words=10)[:2]
    assert second.text.startswith(split_sentences(first.text)[-1])


def test_zero_overlap_has_no_repeats():
    joined = " ".join(c.text for c in chunk_text(sentences(20), max_words=50, overlap_words=0))
    assert joined.count("S7 ") == 1


def test_sentence_longer_than_a_chunk_is_split():
    chunks = chunk_text("w " * 500, max_words=100, overlap_words=20)
    assert all(len(c.text.split()) <= 100 for c in chunks)
    assert sum(len(c.text.split()) for c in chunks) == 500


def test_decimals_are_not_sentence_ends():
    assert split_sentences("It costs 4.5 dollars. Buy it.") == ["It costs 4.5 dollars.", "Buy it."]


@pytest.mark.parametrize(("size", "overlap"), [(0, 0), (10, 10), (10, -1)])
def test_invalid_sizes_are_rejected(size, overlap):
    with pytest.raises(ValueError):
        chunk_text("a", max_words=size, overlap_words=overlap)
