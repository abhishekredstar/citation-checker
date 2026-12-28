import httpx
import pytest

from app import fetcher
from app.config import Settings
from app.fetcher import FetchError, fetch_page

SETTINGS = Settings(_env_file=None, fetch_max_bytes=5_000)
BODY = "The library opened in 1998 and holds forty thousand books. " * 5
HTML = f"<html><head><title>Library</title></head><body><p>{BODY}</p></body></html>"


@pytest.fixture(autouse=True)
def dns(monkeypatch):
    table = {"site.test": ["93.184.216.34"], "inside.test": ["10.0.0.5"],
             "mixed.test": ["93.184.216.34", "127.0.0.1"]}  # fmt: skip

    async def resolve(host, port):
        if host in table:
            return table[host]
        try:
            fetcher.ipaddress.ip_address(host)
        except ValueError as exc:
            raise OSError("no such host") from exc
        return [host]

    monkeypatch.setattr(fetcher, "resolve", resolve)


async def get(url, handler=lambda r: httpx.Response(200, html=HTML)):
    return await fetch_page(url, SETTINGS, httpx.MockTransport(handler))


async def test_extracts_title_and_text():
    page = await get("https://site.test/about")
    assert page.title == "Library"
    assert "opened in 1998" in page.text


async def test_connects_to_checked_ip_but_keeps_hostname():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, html=HTML)

    await get("https://site.test/a", handler)
    assert seen[0].url.host == "93.184.216.34"
    assert seen[0].headers["host"] == "site.test"
    assert seen[0].extensions["sni_hostname"] == "site.test"


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/", "http://169.254.169.254/latest/meta-data", "http://[::1]/",
        "http://[::ffff:10.0.0.1]/", "http://inside.test/", "http://mixed.test/",
        "http://missing.test/", "http://site.test:8080/", "file:///etc/passwd", "nonsense",
    ],
)  # fmt: skip
async def test_unsafe_or_bad_urls_are_never_requested(url):
    def handler(request):
        raise AssertionError("request was sent")

    with pytest.raises(FetchError):
        await get(url, handler)


async def test_redirect_to_private_address_is_blocked():
    with pytest.raises(FetchError, match="private"):
        await get(
            "http://site.test/",
            lambda r: httpx.Response(302, headers={"location": "http://inside.test/admin"}),
        )


@pytest.mark.parametrize(
    ("response", "message"),
    [
        (httpx.Response(404), "HTTP 404"),
        (httpx.Response(200, content=b"%PDF", headers={"content-type": "application/pdf"}), "Only"),
        (httpx.Response(200, text="x" * 6_000), "too large"),
        (httpx.Response(200, text="short"), "readable text"),
        (httpx.Response(302, headers={"location": "/again"}), "too many"),
    ],
)
async def test_bad_responses_have_clear_messages(response, message):
    with pytest.raises(FetchError, match=message):
        await get("http://site.test/", lambda r: response)
