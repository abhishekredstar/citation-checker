"""HTTP layer: validation, limits, caching and error messages."""

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.cache import TTLCache, request_key
from app.config import Settings, get_settings
from app.fetcher import FetchError, fetch_page
from app.gemini_client import ErrorKind, GeminiClient, GeminiError, LLMClient
from app.pipeline import Document, check_answer
from app.rate_limit import DailyCap, RateLimiter
from app.schemas import CheckRequest, CheckResponse, Source

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).parent / "static"

GEMINI_MESSAGES = {
    ErrorKind.AUTH: (503, "The server's Gemini API key is missing or not valid."),
    ErrorKind.RATE_LIMITED: (503, "Gemini's usage limit was reached. Please try again later."),
    ErrorKind.UNAVAILABLE: (502, "Gemini is not responding right now. Please try again."),
    ErrorKind.BAD_RESPONSE: (502, "Gemini returned an unusable reply. Please try again."),
    ErrorKind.BAD_REQUEST: (502, "Gemini could not process this text. Try a shorter input."),
}

RESPONSE_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    # Browsers may keep a copy but must check for a newer one, so updates show up at once.
    "Cache-Control": "no-cache",
}


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, retry_after: int | None = None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.headers = {"Retry-After": str(retry_after)} if retry_after else None


def _error(exc: ApiError) -> JSONResponse:
    return JSONResponse(
        {"error": {"code": exc.code, "message": exc.message}}, exc.status, headers=exc.headers
    )


def create_app(settings: Settings | None = None, client: LLMClient | None = None) -> FastAPI:
    settings = settings or get_settings()
    limiter = RateLimiter(settings.rate_limit_per_minute)
    daily_cap = DailyCap(settings.daily_check_limit)
    cache: TTLCache[CheckResponse] = TTLCache(settings.cache_size, settings.cache_ttl_s)
    # JSON escaping can make the body several times longer than the text inside it.
    max_body = 6 * (settings.max_answer_chars + settings.max_source_chars) + 10_000

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if app.state.client is None:
            try:
                app.state.client = GeminiClient(settings)
            except GeminiError:
                # Start anyway, so the page and /health still work and explain the problem.
                logger.error("GEMINI_API_KEY is not set. Checks will fail until it is.")
        yield

    app = FastAPI(title="Citation Checker", lifespan=lifespan)
    app.state.client = client

    @app.exception_handler(ApiError)
    async def on_api_error(_: Request, exc: ApiError):
        return _error(exc)

    @app.exception_handler(RequestValidationError)
    async def on_invalid(_: Request, exc: RequestValidationError):
        return _error(ApiError(422, "invalid_input", "Add an answer and at least one source."))

    @app.exception_handler(Exception)
    async def on_unexpected(_: Request, exc: Exception):
        return _error(ApiError(500, "internal", "Something went wrong. Please try again."))

    @app.middleware("http")
    async def guard(request: Request, call_next):
        if request.method == "POST":
            length = request.headers.get("content-length", "")
            if not length.isdigit():
                return _error(ApiError(411, "length_required", "Content-Length is required."))
            if int(length) > max_body:
                return _error(ApiError(413, "too_large", "That input is too long."))
        response = await call_next(request)
        if request.url.path not in ("/docs", "/redoc"):  # these load scripts from a CDN
            response.headers.update(RESPONSE_HEADERS)
        return response

    @app.get("/health")
    async def health():
        return {"status": "ok", "gemini_configured": app.state.client is not None}

    @app.get("/api/config")
    async def public_config():
        return {
            "max_answer_chars": settings.max_answer_chars,
            "max_source_chars": settings.max_source_chars,
            "max_sources": settings.max_sources,
            "max_claims": settings.max_claims,
            "model": settings.llm_model,
            "github_url": settings.github_url,
        }

    @app.post("/api/check")
    async def check(request: Request, body: CheckRequest) -> CheckResponse:
        wait = limiter.hit(_client_ip(request, settings))
        if wait:
            raise ApiError(429, "rate_limited", f"Too many checks. Try again in {wait} s.", wait)
        _validate_sizes(body, settings)

        key = request_key(body)
        if cached := cache.get(key):
            return cached.model_copy(
                update={"meta": cached.meta.model_copy(update={"cached": True})}
            )
        if app.state.client is None:
            raise ApiError(503, ErrorKind.AUTH, GEMINI_MESSAGES[ErrorKind.AUTH][1])

        documents, warnings = await _load_documents(body.sources, settings)
        if not daily_cap.try_acquire():
            raise ApiError(
                429, "daily_limit", "This demo has reached today's limit. The example still works."
            )
        try:
            async with asyncio.timeout(settings.check_timeout_s):
                result = await check_answer(app.state.client, body.answer, documents, settings)
        except GeminiError as exc:
            status, message = GEMINI_MESSAGES[exc.kind]
            raise ApiError(status, exc.kind, message) from exc
        except TimeoutError as exc:
            status, message = GEMINI_MESSAGES[ErrorKind.UNAVAILABLE]
            raise ApiError(status, ErrorKind.UNAVAILABLE, message) from exc

        result.meta.warnings = warnings + result.meta.warnings
        cache.set(key, result)
        logger.info(
            "check ok claims=%d latency_ms=%d cost_usd=%.6f",
            result.score.total, result.meta.latency_ms, result.meta.cost_usd,
        )  # fmt: skip
        return result

    @app.get("/", include_in_schema=False)
    async def index():
        return FileResponse(STATIC_DIR / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    return app


def _client_ip(request: Request, settings: Settings) -> str:
    if settings.client_ip_header:
        forwarded = request.headers.get(settings.client_ip_header, "").strip()
        if forwarded:
            return forwarded
    return request.client.host if request.client else "unknown"


def _validate_sizes(body: CheckRequest, settings: Settings) -> None:
    if not body.answer.strip() or not all(s.content.strip() for s in body.sources):
        raise ApiError(422, "invalid_input", "Add an answer and at least one source.")
    if len(body.answer) > settings.max_answer_chars:
        raise ApiError(
            413, "too_large", f"The answer is over {settings.max_answer_chars:,} characters."
        )
    if len(body.sources) > settings.max_sources:
        raise ApiError(413, "too_large", f"Use at most {settings.max_sources} sources.")
    if sum(len(s.content) for s in body.sources) > settings.max_source_chars:
        raise ApiError(
            413, "too_large", f"The sources are over {settings.max_source_chars:,} characters."
        )


async def _load_documents(
    sources: list[Source], settings: Settings
) -> tuple[list[Document], list[str]]:
    async def load(source: Source) -> Document:
        if source.type == "text":
            return Document(source.title.strip(), source.content)
        page = await fetch_page(source.content, settings)
        return Document(source.title.strip() or page.title[:200], page.text)

    try:
        documents = await asyncio.gather(*(load(s) for s in sources))
    except FetchError as exc:
        raise ApiError(422, "fetch_failed", str(exc)) from exc

    # Users cannot shorten a web page, so trim long ones and say so instead of refusing.
    kept, warnings, room = [], [], settings.max_source_chars
    for number, doc in enumerate(documents, start=1):
        if len(doc.text) > room:
            warnings.append(f"Source {number} was too long, so only part of it was used.")
        kept.append(Document(doc.title, doc.text[:room]))
        room -= len(kept[-1].text)
    return kept, warnings


app = create_app()
