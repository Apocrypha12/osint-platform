import pytest

from scripts import email_lookup


def fake_site(name, result):
    async def check(email, client, out):
        out.append({"name": name, "domain": f"{name}.test", **result})
    return check


ANSWERS = {
    "registered": {"exists": True, "rateLimit": False, "emailrecovery": "a***@x.com", "phoneNumber": None},
    "absent": {"exists": False, "rateLimit": False, "emailrecovery": None, "phoneNumber": None},
    "limited": {"exists": False, "rateLimit": True, "emailrecovery": None, "phoneNumber": None},
}


@pytest.fixture
def sites(monkeypatch):
    websites = [fake_site(name, result) for name, result in ANSWERS.items()]
    monkeypatch.setattr(email_lookup, "import_submodules", lambda package: {})
    monkeypatch.setattr(email_lookup, "get_functions", lambda modules: websites)
    monkeypatch.setattr(email_lookup, "gravatar", lambda email: {"exists": False, "avatar_url": None})
    return websites


def test_lists_only_sites_where_the_email_is_registered(sites):
    result = email_lookup.find_accounts("someone@example.com")

    assert result["found"] == [
        {"site": "registered", "domain": "registered.test", "recovery_email": "a***@x.com", "recovery_phone": None}
    ]
    assert result["answered"] == 2
    assert result["total"] == 3
    assert result["rate_limited"] == ["limited"]
    assert result["gravatar"] == {"exists": False, "avatar_url": None}


def test_rejects_text_that_is_not_an_email(sites):
    with pytest.raises(ValueError, match="full email address"):
        email_lookup.find_accounts("not-an-email")


class FakeResponse:
    def __init__(self, status_code):
        self.status_code = status_code


def test_gravatar_uses_md5_of_the_normalized_email(monkeypatch):
    seen = {}

    def fake_get(url, params, timeout):
        seen["url"] = url
        return FakeResponse(200)

    monkeypatch.setattr(email_lookup.httpx, "get", fake_get)
    result = email_lookup.gravatar("  Someone@Example.com ")

    assert seen["url"].endswith("/avatar/" + email_lookup.hashlib.md5(b"someone@example.com").hexdigest())
    assert result["exists"] is True
    assert result["avatar_url"] == seen["url"]


def test_gravatar_404_means_no_picture(monkeypatch):
    monkeypatch.setattr(email_lookup.httpx, "get", lambda url, params, timeout: FakeResponse(404))
    assert email_lookup.gravatar("someone@example.com") == {"exists": False, "avatar_url": None}


def test_records_evidence_for_holehe_and_gravatar(sites, tmp_path):
    import db as database

    path = tmp_path / "e.db"
    database.init_db(path)
    conn = database.connect(path)
    result = email_lookup.find_accounts("someone@example.com", db=conn)

    assert [c["provider"] for c in result["changes"]] == ["holehe", "gravatar"]
    assert result["changes"][0]["first_check"] is True
    assert [g["b"] for g in result["graph"]] == ["site:registered"]
    assert result["graph"][0]["status"] == "observed"
