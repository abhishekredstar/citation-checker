"""Download a user-supplied URL safely and extract its main text.

Visitors choose the URL, so the server must not be tricked into reading internal
addresses (SSRF). Each hop is resolved once, checked, and then connected to by that
exact IP, so DNS cannot change between the check and the request.
"""

import asyncio
import ipaddress
import socket
from dataclasses import dataclass

import httpx
import trafilatura

from app.config import Settings

ALLOWED_TYPES = ("text/html", "text/plain", "application/xhtml+xml")
MIN_TEXT_CHARS = 100


class FetchError(Exception):
    """The message is shown to the user."""


@dataclass(frozen=True)
class Page:
    title: str
    text: str


async def resolve(host: str, port: int) -> list[str]:
    infos = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return [info[4][0] for info in infos]


async def _safe_ip(url: httpx.URL) -> str:
    if url.scheme not in ("http", "https") or not url.host:
        raise FetchError("Only http and https links are supported.")
    if url.port not in (None, 80, 443):
        raise FetchError("Links with a custom port are not supported.")
    try:
        addresses = await resolve(url.host, url.port or (443 if url.scheme == "https" else 80))
    except OSError as exc:
        raise FetchError(f"Could not find the site {url.host}.") from exc
    # Reject if any address is non-public, not just the first one.
    if not addresses or not all(_is_public(a) for a in addresses):
        raise FetchError("This link points to a private address and cannot be fetched.")
    return addresses[0]


def _is_public(address: str) -> bool:
    ip = ipaddress.ip_address(address.split("%")[0])
    ip = getattr(ip, "ipv4_mapped", None) or ip
    return ip.is_global and not ip.is_multicast


async def fetch_page(
    raw_url: str, settings: Settings, transport: httpx.AsyncBaseTransport | None = None
) -> Page:
    try:
        url = httpx.URL(raw_url.strip())
    except httpx.InvalidURL as exc:
        raise FetchError("This does not look like a valid link.") from exc

    try:
        async with (
            asyncio.timeout(settings.fetch_timeout_s),
            httpx.AsyncClient(transport=transport, trust_env=False) as client,
        ):
            body, content_type = await _download(client, url, settings)
    except (httpx.HTTPError, TimeoutError) as exc:
        raise FetchError(f"Could not load {url.host}. Try pasting the text instead.") from exc

    # Parsing is CPU-bound, so keep it off the event loop.
    page = await asyncio.to_thread(_extract, body, content_type, url.host)
    if len(page.text) < MIN_TEXT_CHARS:
        raise FetchError(
            f"Could not find readable text at {url.host}. Try pasting the text instead."
        )
    return page


async def _download(
    client: httpx.AsyncClient, url: httpx.URL, settings: Settings
) -> tuple[bytes, str]:
    for _ in range(settings.fetch_max_redirects + 1):
        ip = await _safe_ip(url)
        request = client.build_request(
            "GET",
            url.copy_with(host=ip),
            headers={"Host": url.netloc.decode(), "User-Agent": "Mozilla/5.0 CitationChecker/1.0"},
            # TLS must still validate the certificate against the real hostname.
            extensions={"sni_hostname": url.host},
        )
        response = await client.send(request, stream=True)
        try:
            if response.has_redirect_location:
                url = url.join(response.headers["location"])
                continue
            if response.status_code != 200:
                raise FetchError(f"{url.host} returned an error (HTTP {response.status_code}).")
            content_type = response.headers.get("content-type", "").split(";")[0].strip().lower()
            if content_type not in ALLOWED_TYPES:
                raise FetchError("Only web pages and plain text links are supported.")
            body = bytearray()
            async for part in response.aiter_bytes():
                body += part
                if len(body) > settings.fetch_max_bytes:
                    raise FetchError("That page is too large.")
            return bytes(body), content_type
        finally:
            await response.aclose()
    raise FetchError("That link redirects too many times.")


def _extract(body: bytes, content_type: str, host: str) -> Page:
    if content_type == "text/plain":
        return Page(host, body.decode("utf-8", errors="replace").strip())
    text = trafilatura.extract(body, include_comments=False) or ""
    metadata = trafilatura.extract_metadata(body)
    return Page((metadata.title if metadata else None) or host, text.strip())
