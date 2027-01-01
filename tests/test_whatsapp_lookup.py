import pytest

from scripts import whatsapp_lookup


class FakeResponse:
    def __init__(self, status_code, body):
        self.status_code = status_code
        self._body = body
        self.text = str(body)

    def json(self):
        return self._body


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv("WHATSAPP_RAPIDAPI_KEY", "test-key")


def test_asks_for_the_key_when_missing(monkeypatch):
    monkeypatch.delenv("WHATSAPP_RAPIDAPI_KEY", raising=False)
    with pytest.raises(ValueError, match="WHATSAPP_RAPIDAPI_KEY"):
        whatsapp_lookup.lookup("+15551234567", "about")


def test_rejects_a_number_without_digits(key):
    with pytest.raises(ValueError, match="country code"):
        whatsapp_lookup.lookup("call me", "about")


def test_rejects_an_unknown_section(key):
    with pytest.raises(ValueError, match="Unknown section"):
        whatsapp_lookup.lookup("+15551234567", "everything")


def test_sends_the_number_with_the_key_and_returns_json(key, monkeypatch):
    seen = {}

    def fake_get(url, headers, params, timeout):
        seen.update(url=url, headers=headers, params=params)
        return FakeResponse(200, {"status": "ok"})

    monkeypatch.setattr(whatsapp_lookup.httpx, "get", fake_get)
    result = whatsapp_lookup.lookup("+1 (555) 123-4567", "about")

    assert seen["url"].endswith("/about")
    assert seen["headers"]["x-rapidapi-key"] == "test-key"
    assert seen["params"] == {"phone": "+15551234567"}
    assert result == {"section": "about", "data": {"status": "ok"}}


def test_business_check_posts_the_number_as_json(key, monkeypatch):
    seen = {}

    def fake_post(url, headers, json, timeout):
        seen["json"] = json
        return FakeResponse(200, {"business": False})

    monkeypatch.setattr(whatsapp_lookup.httpx, "post", fake_post)
    whatsapp_lookup.lookup("+15551234567", "business")
    assert seen["json"] == {"phone": "+15551234567"}


def test_reports_a_rejected_request(key, monkeypatch):
    monkeypatch.setattr(whatsapp_lookup.httpx, "get", lambda *a, **k: FakeResponse(403, "forbidden"))
    with pytest.raises(ValueError, match="403"):
        whatsapp_lookup.lookup("+15551234567", "about")
