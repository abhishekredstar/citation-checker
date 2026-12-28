"""Data shapes: what Gemini must return, and what the HTTP API accepts and returns."""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class Label(StrEnum):
    SUPPORTED = "supported"
    PARTIAL = "partially_supported"
    UNSUPPORTED = "unsupported"


# --- Gemini structured output -------------------------------------------------


class ExtractedClaim(BaseModel):
    text: str = Field(description="One self-contained factual claim, with pronouns resolved.")
    answer_span: str = Field(description="The exact words of the answer that state this claim.")


class ExtractionResult(BaseModel):
    claims: list[ExtractedClaim]


class Verdict(BaseModel):
    # The label comes last on purpose: the model writes fields in order, so it
    # finds the evidence and explains it before committing to a label.
    evidence_quote: str = Field(
        description="The most relevant passage text, copied word for word. Empty if none."
    )
    explanation: str = Field(description="One or two short sentences justifying the label.")
    label: Label


# --- HTTP API -----------------------------------------------------------------


class Source(BaseModel):
    type: Literal["text", "url"] = "text"
    title: str = Field(default="", max_length=200)
    content: str = Field(min_length=1)


class CheckRequest(BaseModel):
    answer: str = Field(min_length=1)
    sources: list[Source] = Field(min_length=1)


class ClaimResult(BaseModel):
    id: int
    text: str
    start: int
    end: int
    label: Label
    evidence_quote: str
    quote_verified: bool
    source_index: int | None
    explanation: str


class Score(BaseModel):
    supported: int
    partially_supported: int
    unsupported: int
    total: int


class Meta(BaseModel):
    latency_ms: int
    input_tokens: int
    output_tokens: int
    embedding_tokens: int
    cost_usd: float
    cached: bool = False
    claims_truncated: bool = False


class CheckResponse(BaseModel):
    score: Score
    claims: list[ClaimResult]
    source_titles: list[str]
    meta: Meta
