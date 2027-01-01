import pytest

from scripts import domain_lookup


class FakeResponse:
    def __init__(self, status_code=200, body=None):
        self.status_code = status_code
        self._body = body

    def json(self):
        return self._body

    def raise_for_status(self):
        if self.status_code != 200:
            raise domain_lookup.httpx.HTTPStatusError("bad", request=None, response=None)


RDAP = {
    "status": ["active"],
    "events": [{"eventAction": "registration", "eventDate": "1995-08-14T04:00:00Z"},
               {"eventAction": "expiration", "eventDate": "2030-08-13T04:00:00Z"}],
    "nameservers": [{"ldhName": "ns1.example-dns.net"}],
    "entities": [{"roles": ["registrar"], "vcardArray": ["vcard", [["version", {}, "text", "3.0"],
                                                                  ["fn", {}, "text", "Example Registrar, Inc."]]]}],
}


def fake_get(url, **kwargs):
    if url.startswith("https://rdap.org/"):
        return FakeResponse(200, RDAP)
    if url.startswith("https://dns.google/"):
        kind = kwargs["params"]["type"]
        answers = {"A": [{"data": "93.184.216.34"}]} if kind == "A" else {}
        return FakeResponse(200, {"Answer": answers.get(kind, [])} if answers else {})
    if url.startswith("https://crt.sh/"):
        return FakeResponse(200, [{"name_value": "www.example.com\n*.example.com"},
                                  {"name_value": "mail.example.com"},
                                  {"name_value": "other.net"}])
    raise AssertionError(url)


@pytest.fixture
def network(monkeypatch):
    monkeypatch.setattr(domain_lookup.httpx, "get", fake_get)


def test_combines_registration_dns_and_certificate_names(network):
    result = domain_lookup.lookup("Example.com")

    assert result["domain"] == "example.com"
    assert result["registration"]["registrar"] == "Example Registrar, Inc."
    assert result["registration"]["events"]["expiration"] == "2030-08-13T04:00:00Z"
    assert result["registration"]["nameservers"] == ["ns1.example-dns.net"]
    assert result["dns"] == {"A": ["93.184.216.34"]}
    assert result["subdomains"] == ["mail.example.com", "www.example.com"]
    assert result["errors"] == {}


def test_reports_unregistered_domains(monkeypatch):
    monkeypatch.setattr(domain_lookup.httpx, "get", lambda url, **kw: FakeResponse(404))
    result = domain_lookup.lookup("nothing-here-7391.com")
    assert result["registration"] == {"registered": False}


def test_a_failing_source_is_reported_and_others_still_answer(monkeypatch):
    def flaky(url, **kwargs):
        if url.startswith("https://crt.sh/"):
            raise domain_lookup.httpx.ConnectError("down")
        return fake_get(url, **kwargs)

    monkeypatch.setattr(domain_lookup.httpx, "get", flaky)
    result = domain_lookup.lookup("example.com")
    assert result["subdomains"] == []
    assert "certificates" in result["errors"]
    assert result["registration"]["registered"] is True


@pytest.mark.parametrize("bad", ["localhost", "has space.com", "-x.com", ""])
def test_rejects_things_that_are_not_domains(bad):
    with pytest.raises(ValueError):
        domain_lookup.lookup(bad)
