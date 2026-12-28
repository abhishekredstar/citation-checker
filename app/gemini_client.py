"""Thin async wrapper around the google-genai SDK.

It adds what the rest of the app needs: one error type, retries with backoff,
schema-validated JSON and token accounting. Nothing else imports the SDK.
"""

import asyncio
import logging
import random
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol, TypeVar

import httpx
from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.config import Settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)

RETRYABLE_STATUS = {408, 429, 500, 502, 503, 504}


@dataclass
class Usage:
    """Token counts as reported by the API. Thinking tokens are billed as output."""

    input_tokens: int = 0
    output_tokens: int = 0
    embedding_tokens: int = 0

    def __add__(self, other: "Usage") -> "Usage":
        return Usage(
            self.input_tokens + other.input_tokens,
            self.output_tokens + other.output_tokens,
            self.embedding_tokens + other.embedding_tokens,
        )

    def cost_usd(self, settings: Settings) -> float:
        return (
            self.input_tokens * settings.llm_input_price
            + self.output_tokens * settings.llm_output_price
            + self.embedding_tokens * settings.embedding_price
        ) / 1_000_000


class ErrorKind(StrEnum):
    AUTH = "auth"
    RATE_LIMITED = "rate_limited"
    UNAVAILABLE = "unavailable"
    BAD_RESPONSE = "bad_response"
    BAD_REQUEST = "bad_request"


class GeminiError(Exception):
    def __init__(self, kind: ErrorKind, detail: str = ""):
        super().__init__(f"{kind}: {detail}" if detail else str(kind))
        self.kind = kind


class LLMClient(Protocol):
    """What the pipeline depends on. Tests supply a fake."""

    async def generate_json(self, prompt: str, system: str, schema: type[T]) -> tuple[T, Usage]: ...

    async def generate_text(self, prompt: str, system: str) -> tuple[str, Usage]: ...

    async def embed(self, texts: list[str]) -> tuple[list[list[float]], Usage]: ...


def _status_of(exc: Exception) -> int | None:
    """The SDK has two error families: one uses `status_code`, the other `code`."""
    for attr in ("status_code", "code"):
        value = getattr(exc, attr, None)
        if isinstance(value, int):
            return value
    return None


def _is_network_error(exc: Exception) -> bool:
    if isinstance(exc, (httpx.TransportError, TimeoutError, ConnectionError)):
        return True
    return type(exc).__name__ in {"APIConnectionError", "APITimeoutError", "NoResponseError"}


def classify_error(exc: Exception) -> tuple[ErrorKind, bool]:
    """Map an SDK exception to (kind, should_retry)."""
    status = _status_of(exc)
    if status == 429:
        return ErrorKind.RATE_LIMITED, True
    if status in (401, 403) or (status == 400 and "api key" in str(exc).lower()):
        return ErrorKind.AUTH, False
    if status in RETRYABLE_STATUS or _is_network_error(exc):
        return ErrorKind.UNAVAILABLE, True
    if status is not None and 400 <= status < 500:
        return ErrorKind.BAD_REQUEST, False
    return ErrorKind.UNAVAILABLE, False


class GeminiClient:
    def __init__(self, settings: Settings, client: genai.Client | None = None):
        self._settings = settings
        self._semaphore = asyncio.Semaphore(settings.max_concurrency)
        if client is None:
            key = settings.gemini_api_key.get_secret_value()
            if not key:
                raise GeminiError(ErrorKind.AUTH, "GEMINI_API_KEY is not set")
            client = genai.Client(
                api_key=key,
                http_options=types.HttpOptions(
                    timeout=int(settings.request_timeout_s * 1000),
                    # Retries are handled below, so switch the SDK's own off.
                    retry_options=types.HttpRetryOptions(attempts=1),
                ),
            )
        self._client = client

    async def _with_retries(self, call):
        attempts = self._settings.max_attempts
        for attempt in range(1, attempts + 1):
            try:
                async with self._semaphore:
                    return await call()
            except GeminiError as exc:
                kind, retry, cause = exc.kind, exc.kind is ErrorKind.BAD_RESPONSE, exc
            except Exception as exc:  # the SDK's two error families share no base class
                (kind, retry), cause = classify_error(exc), exc
            # Log type and status only: SDK messages can echo request content.
            logger.warning(
                "Gemini call failed (attempt %d/%d): %s status=%s",
                attempt,
                attempts,
                type(cause).__name__,
                _status_of(cause),
            )
            if not retry or attempt == attempts:
                raise GeminiError(kind, type(cause).__name__) from cause
            delay = min(
                self._settings.backoff_max_s, self._settings.backoff_base_s * 2 ** (attempt - 1)
            )
            await asyncio.sleep(delay * random.uniform(0.5, 1.0))

    async def _interact(self, prompt: str, system: str, **extra) -> tuple[str, Usage]:
        interaction = await self._client.aio.interactions.create(
            model=self._settings.llm_model,
            input=prompt,
            system_instruction=system,
            store=False,  # the API keeps requests by default; visitors' text should not be kept
            generation_config={"thinking_level": self._settings.thinking_level},
            timeout=self._settings.request_timeout_s,
            **extra,
        )
        usage = interaction.usage
        text = interaction.output_text
        if not text:
            raise GeminiError(ErrorKind.BAD_RESPONSE, "empty response")
        return text, Usage(
            input_tokens=getattr(usage, "total_input_tokens", None) or 0,
            output_tokens=(getattr(usage, "total_output_tokens", None) or 0)
            + (getattr(usage, "total_thought_tokens", None) or 0),
        )

    async def generate_text(self, prompt: str, system: str) -> tuple[str, Usage]:
        return await self._with_retries(lambda: self._interact(prompt, system))

    async def generate_json(self, prompt: str, system: str, schema: type[T]) -> tuple[T, Usage]:
        async def call():
            text, usage = await self._interact(
                prompt,
                system,
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": schema.model_json_schema(),
                },
            )
            return parse_json(text, schema), usage

        return await self._with_retries(call)

    async def embed(self, texts: list[str]) -> tuple[list[list[float]], Usage]:
        """Embed each text separately. Order is preserved."""
        if not texts:
            return [], Usage()

        async def call():
            # Each text needs its own Content object. A plain list of strings would be
            # merged into a single vector by gemini-embedding-2.
            response = await self._client.aio.models.embed_content(
                model=self._settings.embedding_model,
                contents=[types.Content(parts=[types.Part(text=t)]) for t in texts],
                config=types.EmbedContentConfig(
                    output_dimensionality=self._settings.embedding_dimensions
                ),
            )
            vectors = [e.values for e in response.embeddings or []]
            if len(vectors) != len(texts):
                raise GeminiError(ErrorKind.BAD_RESPONSE, "embedding count mismatch")
            return vectors, Usage(embedding_tokens=_embedding_tokens(response, texts))

        return await self._with_retries(call)


def _embedding_tokens(response, texts: list[str]) -> int:
    meta = getattr(response, "usage_metadata", None)
    reported = getattr(meta, "prompt_token_count", None) or getattr(meta, "total_token_count", None)
    if reported:
        return int(reported)
    # Fall back to the documented rule of thumb of ~4 characters per token.
    return sum(len(t) for t in texts) // 4


def parse_json[M: BaseModel](text: str, schema: type[M]) -> M:
    """Validate model output. Schema mode makes failures rare, but truncation can still happen."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0]
    try:
        return schema.model_validate_json(cleaned)
    except ValidationError as exc:
        raise GeminiError(ErrorKind.BAD_RESPONSE, f"invalid {schema.__name__} JSON") from exc
