import db as database
from scripts import evidence


def make_db(tmp_path):
    path = tmp_path / "e.db"
    database.init_db(path)
    return database.connect(path)


def link(b, status="observed"):
    return {"a": "email:x@example.com", "relation": "registered on", "b": b, "status": status, "source": "s"}


def test_first_check_records_everything_as_new(tmp_path):
    conn = make_db(tmp_path)
    change = evidence.record(conn, "email:x@example.com", "holehe", [link("site:A"), link("site:B")])

    assert change["first_check"] is True
    assert len(change["added"]) == 2
    assert change["not_seen"] == []


def test_a_link_missing_from_a_later_good_run_is_not_seen_not_gone(tmp_path):
    conn = make_db(tmp_path)
    evidence.record(conn, "email:x@example.com", "holehe", [link("site:A"), link("site:B")])
    change = evidence.record(conn, "email:x@example.com", "holehe", [link("site:A")])

    assert change["first_check"] is False
    assert change["added"] == []
    assert [n["b"] for n in change["not_seen"]] == ["site:B"]
    assert {g["b"] for g in evidence.graph(conn, "email:x@example.com")} == {"site:A", "site:B"}


def test_a_failed_run_compares_nothing_and_keeps_old_links(tmp_path):
    conn = make_db(tmp_path)
    evidence.record(conn, "email:x@example.com", "holehe", [link("site:A")])
    change = evidence.record(conn, "email:x@example.com", "holehe", [], ok=False)

    assert change["errored"] is True
    assert change["not_seen"] == []
    assert len(evidence.graph(conn, "email:x@example.com")) == 1


def test_a_new_status_updates_the_link_without_duplicating_it(tmp_path):
    conn = make_db(tmp_path)
    evidence.record(conn, "email:x@example.com", "holehe", [link("site:A", "possible")])
    evidence.record(conn, "email:x@example.com", "holehe", [link("site:A", "observed")])

    rows = evidence.graph(conn, "email:x@example.com")
    assert len(rows) == 1
    assert rows[0]["status"] == "observed"
