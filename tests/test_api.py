import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.gemini_client import ErrorKind, GeminiError
from app.main import create_app
from app.schemas import Verdict
from tests.test_pipeline import ANSWER, DOCS, fake

BODY = {"answer": ANSWER, "sources": [{"title": d.title, "content": d.text} for d in DOCS]}


def make(llm=None, **overrides):
    settings = Settings(_env_file=None, gemini_api_key="", **overrides)
    return TestClient(create_app(settings, llm or fake()), raise_server_exceptions=False)


def error(response):
    return response.status_code, response.json()["error"]["code"]


def test_health_reports_missing_key():
    assert make().get("/health").json() == {"status": "ok", "gemini_configured": True}
    settings = Settings(_env_file=None, gemini_api_key="")
    with TestClient(create_app(settings)) as api:
        assert api.get("/health").json()["gemini_configured"] is False
        assert error(api.post("/api/check", json=BODY)) == (503, "auth")


def test_check_then_cached():
    llm = fake()
    api = make(llm)
    first = api.post("/api/check", json=BODY).json()
    calls = len(llm.json_prompts)
    second = api.post("/api/check", json=BODY).json()
    assert first["score"]["supported"] == 1 and first["score"]["total"] == 2
    assert (first["meta"]["cached"], second["meta"]["cached"]) == (False, True)
    assert second["claims"] == first["claims"]
    assert len(llm.json_prompts) == calls


def test_rate_limit_per_ip():
    api = make(rate_limit_per_minute=2, client_ip_header="X-Real-Visitor")
    a, b = {"X-Real-Visitor": "1.1.1.1"}, {"X-Real-Visitor": "2.2.2.2"}
    assert [api.post("/api/check", json=BODY, headers=a).status_code for _ in range(2)] == [200] * 2
    blocked = api.post("/api/check", json=BODY, headers=a)
    assert error(blocked) == (429, "rate_limited")
    assert int(blocked.headers["retry-after"]) > 0
    assert api.post("/api/check", json=BODY, headers=b).status_code == 200


def test_forwarded_header_is_ignored_unless_configured():
    api = make(rate_limit_per_minute=1)
    api.post("/api/check", json=BODY, headers={"X-Forwarded-For": "1.1.1.1"})
    again = api.post("/api/check", json=BODY, headers={"X-Forwarded-For": "2.2.2.2"})
    assert again.status_code == 429


def test_daily_cap_counts_only_uncached_checks():
    api = make(daily_check_limit=1)
    assert api.post("/api/check", json=BODY).status_code == 200
    assert api.post("/api/check", json=BODY).status_code == 200
    other = {**BODY, "answer": "Something else."}
    assert error(api.post("/api/check", json=other)) == (429, "daily_limit")


@pytest.mark.parametrize(
    ("body", "status"),
    [
        ({"answer": "", "sources": BODY["sources"]}, 422),
        ({"answer": "  ", "sources": BODY["sources"]}, 422),
        ({"answer": "a", "sources": []}, 422),
        ({"answer": "a" * 51, "sources": BODY["sources"]}, 413),
        ({"answer": "a", "sources": [{"content": "b" * 201}]}, 413),
        ({"answer": "a", "sources": [{"content": "b"}] * 3}, 413),
        ({"answer": "a" * 100_000, "sources": BODY["sources"]}, 413),
    ],
)
def test_input_limits(body, status):
    llm = fake()
    api = make(llm, max_answer_chars=50, max_source_chars=200, max_sources=2)
    assert api.post("/api/check", json=body).status_code == status
    assert llm.json_prompts == []


@pytest.mark.parametrize(
    ("kind", "status"), [(ErrorKind.RATE_LIMITED, 503), (ErrorKind.UNAVAILABLE, 502)]
)
def test_gemini_failures_have_clear_messages_and_are_not_cached(kind, status):
    llm = fake(GeminiError(kind))
    api = make(llm)
    response = api.post("/api/check", json=BODY)
    assert error(response) == (status, kind)
    assert "Gemini" in response.json()["error"]["message"]
    llm.json_replies[Verdict] = fake().json_replies[Verdict]
    assert api.post("/api/check", json=BODY).status_code == 200


def test_unexpected_errors_do_not_leak_details():
    response = make(fake(ValueError("secret detail"))).post("/api/check", json=BODY)
    assert response.status_code == 500
    assert "secret" not in response.text


def test_private_url_source_is_rejected():
    body = {"answer": "a", "sources": [{"type": "url", "content": "http://127.0.0.1/"}]}
    assert error(make().post("/api/check", json=body)) == (422, "fetch_failed")


@pytest.mark.parametrize("path", ["/", "/static/app.js", "/static/examples.json"])
def test_browsers_must_check_for_updates(path):
    api = make()
    first = api.get(path)
    assert first.headers["cache-control"] == "no-cache"
    unchanged = api.get(path, headers={"If-None-Match": first.headers["etag"]})
    assert unchanged.status_code == (200 if path == "/" else 304)
