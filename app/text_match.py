"""Find model-quoted text inside the original text, tolerating cosmetic differences."""

import re

_EQUIVALENT = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
                             "\u2013": "-", "\u2014": "-", "\u2011": "-", "\u00a0": " "})  # fmt: skip


def find_span(needle: str, haystack: str) -> tuple[int, int] | None:
    """Locate `needle`, ignoring case, whitespace runs and curly/straight punctuation."""
    words = needle.translate(_EQUIVALENT).split()
    if not words:
        return None
    pattern = r"\s+".join(re.escape(w) for w in words)
    # Every replacement above is one character for one, so offsets still match the original.
    match = re.search(pattern, haystack.translate(_EQUIVALENT), re.IGNORECASE)
    return match.span() if match else None


def contains_quote(quote: str, text: str) -> bool:
    """True if the quote is in the text. Parts joined by an ellipsis are checked one by one."""
    parts = [p.strip(" \"'\u201c\u201d") for p in re.split(r"\.\.\.|\u2026", quote)]
    parts = [p for p in parts if p]
    return bool(parts) and all(find_span(p, text) for p in parts)
