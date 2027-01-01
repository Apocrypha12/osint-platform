import pytest

from db import connect, init_db
from scripts import evidence, username_findings
from scripts.username_dossier import shows_person


@pytest.fixture
def conn(tmp_path):
    init_db(tmp_path / "f.db")
    conn = connect(tmp_path / "f.db")
    yield conn
    conn.close()


def maigret(conn, *links):
    evidence.record(conn, "username:sam", "maigret", [
        {"a": "username:sam", "relation": "claims handle on", "b": f"site:{site}", "status": status, "source": url}
        for site, url, status in links])


def test_both_searches_become_one_list(conn, monkeypatch):
    monkeypatch.setattr(username_findings, "_page", lambda url: "nothing")
    username_findings.save_list("Sam", [{"site": "GitHub", "url": "https://www.github.com/sam"},
                                        {"site": "Blog", "url": "https://blog.test/sam"}], True, "Sam Jones", db=conn)
    maigret(conn, ("GitHub", "https://github.com/Sam/", "likely"))
    result = username_findings.saved("sam", db=conn)

    assert [(a["site"], a["likely"], a["seen"], a["new"]) for a in result["accounts"]] == [
        ("GitHub", True, True, False), ("Blog", False, True, False)]
    assert result["checked_at"]


def test_a_second_search_marks_new_and_missing_ones(conn):
    maigret(conn, ("A", "https://a.test/sam", "possible"))
    maigret(conn, ("B", "https://b.test/sam", "possible"))
    assert {a["site"]: (a["seen"], a["new"]) for a in username_findings.saved("sam", db=conn)["accounts"]} == {
        "A": (False, False), "B": (True, True)}


def test_a_stopped_search_does_not_replace_the_last_one(conn):
    username_findings.save_list("sam", [{"site": "A", "url": "https://a.test/sam"}], True, db=conn)
    username_findings.save_list("sam", [], False, db=conn)
    assert username_findings.saved("sam", db=conn)["accounts"][0]["seen"] is True


def test_nothing_saved_yet(conn):
    assert username_findings.saved("nobody", db=conn) == {"accounts": [], "checked_at": None}


@pytest.mark.parametrize("name, username, expected", [
    ("Sam Jones ♡ | NYC", "sam", True),
    ("Sam", "sam", False),
    ("Sam Jones", "sam.jones_99", False),
    ("", "sam", False),
])
def test_only_a_real_name_ties_a_page_to_the_person(name, username, expected):
    assert shows_person("<b>sam&nbsp; jones</b> sam.jones_99", name, username) is expected
