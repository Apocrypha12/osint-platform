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
    return websites


def test_lists_only_sites_where_the_email_is_registered(sites):
    result = email_lookup.find_accounts("someone@example.com")

    assert result["found"] == [
        {"site": "registered", "domain": "registered.test", "recovery_email": "a***@x.com", "recovery_phone": None}
    ]
    assert result["answered"] == 2
    assert result["total"] == 3
    assert result["rate_limited"] == ["limited"]


def test_rejects_text_that_is_not_an_email(sites):
    with pytest.raises(ValueError, match="full email address"):
        email_lookup.find_accounts("not-an-email")
