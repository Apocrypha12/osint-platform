import json
import subprocess

import pytest

from scripts import username_dossier


def fake_maigret(report):
    def run(args, **kwargs):
        folder = args[args.index("-fo") + 1]
        name = args[3]
        with open(f"{folder}/report_{name}_simple.json", "w", encoding="utf-8") as f:
            json.dump(report, f)
        return subprocess.CompletedProcess(args, 0)
    return run


class FakePage:
    def __init__(self, status_code, text):
        self.status_code = status_code
        self.text = text


def pages(by_url):
    def get(url, timeout, follow_redirects):
        status, text = by_url.get(url, (404, ""))
        return FakePage(status, text)
    return get


def claimed(site, url):
    return {site: {"status": {"site_name": site, "url": url, "status": "Claimed"}}}


def test_keeps_a_hit_whose_page_shows_the_handle(monkeypatch):
    monkeypatch.setattr(username_dossier.subprocess, "run", fake_maigret(claimed("Wiki", "https://w.test/sam")))
    monkeypatch.setattr(username_dossier.httpx, "get", pages({"https://w.test/sam": (200, "Profile of sam")}))
    result = username_dossier.find_handle("sam", top_sites=20)

    assert [f["site"] for f in result["found"]] == ["Wiki"]
    assert result["found"][0]["confidence"] == "candidate"
    assert result["unverified"] == 0


def test_display_name_on_the_page_makes_a_hit_likely(monkeypatch):
    monkeypatch.setattr(username_dossier.subprocess, "run", fake_maigret(claimed("Wiki", "https://w.test/sam")))
    monkeypatch.setattr(username_dossier.httpx, "get",
                        pages({"https://w.test/sam": (200, "sam · Sam Jones, bio")}))
    result = username_dossier.find_handle("sam", display_name="Sam Jones")

    assert result["found"][0]["confidence"] == "likely"


def test_drops_a_site_that_shows_any_name(monkeypatch):
    def echo(url, timeout, follow_redirects):
        return FakePage(200, f"Log in to see {url.rsplit('/', 1)[1]}")

    monkeypatch.setattr(username_dossier.subprocess, "run", fake_maigret(claimed("Echo", "https://e.test/sam")))
    monkeypatch.setattr(username_dossier.httpx, "get", echo)
    result = username_dossier.find_handle("sam")

    assert result["found"] == []
    assert result["unverified"] == 1


@pytest.mark.parametrize("url, control", [
    ("https://github.test/git", "https://github.test/"),
    ("https://sam.blog.test", ".blog.test"),
])
def test_made_up_name_replaces_only_the_username(monkeypatch, url, control):
    name, seen = ("git" if "github" in url else "sam"), []

    def get(address, timeout, follow_redirects):
        seen.append(address)
        return FakePage(200 if address == url else 404, name)

    monkeypatch.setattr(username_dossier.httpx, "get", get)
    assert username_dossier._tier(url, name, "") == "candidate"
    assert control in seen[1] and "zq" in seen[1]


def test_drops_pages_that_do_not_show_the_handle_or_do_not_load(monkeypatch):
    report = {
        **claimed("NoHandle", "https://a.test/u"),
        **claimed("Gone", "https://b.test/u"),
        **claimed("Offline", "https://c.test/u"),
    }
    monkeypatch.setattr(username_dossier.subprocess, "run", fake_maigret(report))
    monkeypatch.setattr(username_dossier.httpx, "get", pages({
        "https://a.test/u": (200, "nothing here"),
        "https://b.test/u": (404, "sam"),
        "https://c.test/u": (500, "sam"),
    }))
    result = username_dossier.find_handle("sam")

    assert result["found"] == []
    assert result["unverified"] == 3


def test_a_check_that_writes_no_report_is_an_error_not_an_empty_result(monkeypatch):
    monkeypatch.setattr(username_dossier.subprocess, "run",
                        lambda args, **kw: subprocess.CompletedProcess(args, 1))
    with pytest.raises(ValueError, match="did not finish"):
        username_dossier.find_handle("sam")


def test_empty_report_means_no_hits(monkeypatch):
    monkeypatch.setattr(username_dossier.subprocess, "run", fake_maigret({}))
    assert username_dossier.find_handle("nobody", top_sites=5)["found"] == []


def test_records_verified_links_when_given_a_database(monkeypatch, tmp_path):
    import db as database

    path = tmp_path / "d.db"
    database.init_db(path)
    conn = database.connect(path)
    monkeypatch.setattr(username_dossier.subprocess, "run", fake_maigret(claimed("Wiki", "https://w.test/sam")))
    monkeypatch.setattr(username_dossier.httpx, "get", pages({"https://w.test/sam": (200, "sam")}))
    result = username_dossier.find_handle("sam", db=conn)

    assert result["changes"][0]["first_check"] is True
    assert result["graph"][0]["status"] == "possible"
    assert result["graph"][0]["b"] == "site:Wiki"


@pytest.mark.parametrize("bad", ["-rf", "has space", "a/b", ""])
def test_rejects_usernames_that_could_change_the_command(bad):
    with pytest.raises(ValueError):
        username_dossier.find_handle(bad)
