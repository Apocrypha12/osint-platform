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


def test_keeps_only_claimed_hits(monkeypatch):
    report = {
        "Wikipedia": {"status": {"site_name": "Wikipedia", "url": "https://en.wikipedia.org/wiki/User:sam",
                                 "status": "Claimed"}},
        "GitHub": {"status": {"site_name": "GitHub", "url": "https://github.com/sam", "status": "Unknown"}},
    }
    monkeypatch.setattr(username_dossier.subprocess, "run", fake_maigret(report))
    result = username_dossier.find_handle("sam", top_sites=20)

    assert result["found"] == [{
        "site": "Wikipedia",
        "url": "https://en.wikipedia.org/wiki/User:sam",
        "confidence": "candidate",
        "note": username_dossier.CANDIDATE,
    }]
    assert result["sites_checked"] == 20


def test_empty_report_means_no_hits(monkeypatch):
    monkeypatch.setattr(username_dossier.subprocess, "run", fake_maigret({}))
    assert username_dossier.find_handle("nobody", top_sites=5)["found"] == []


@pytest.mark.parametrize("bad", ["-rf", "has space", "a/b", ""])
def test_rejects_usernames_that_could_change_the_command(bad):
    with pytest.raises(ValueError):
        username_dossier.find_handle(bad)


def test_records_candidate_links_when_given_a_database(monkeypatch, tmp_path):
    import db as database

    path = tmp_path / "d.db"
    database.init_db(path)
    conn = database.connect(path)
    report = {"Wikipedia": {"status": {"site_name": "Wikipedia", "url": "https://en.wikipedia.org/wiki/User:sam",
                                       "status": "Claimed"}}}
    monkeypatch.setattr(username_dossier.subprocess, "run", fake_maigret(report))
    result = username_dossier.find_handle("sam", top_sites=20, db=conn)

    assert result["changes"][0]["first_check"] is True
    assert result["graph"][0]["status"] == "possible"
    assert result["graph"][0]["b"] == "site:Wikipedia"
