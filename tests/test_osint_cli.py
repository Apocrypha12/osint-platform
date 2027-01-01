import json

import pytest

import osint
from scripts import domain_lookup, email_lookup


def test_checks_every_value_once_from_arguments_and_file(tmp_path, capsys):
    numbers = tmp_path / "numbers.txt"
    numbers.write_text("# mine\n+447912345678\n\n+12025550123\n", encoding="utf-8")
    assert osint.main(["phone", "+447912345678", "--file", str(numbers), "--json"]) == 0
    assert [r["query"] for r in json.loads(capsys.readouterr().out)] == ["+447912345678", "+12025550123"]


def test_one_bad_value_does_not_stop_the_rest(capsys):
    assert osint.main(["phone", "nonsense", "+447912345678"]) == 1
    out = capsys.readouterr().out
    assert "Failed: Start the number with +" in out
    assert "valid, mobile, GB" in out


def test_library_messages_stay_out_of_the_json(monkeypatch, capsys):
    def noisy(value):
        print("library banner")
        return {"domain": value}

    monkeypatch.setattr(domain_lookup, "lookup", noisy)
    osint.main(["domain", "example.com", "--json"])
    assert json.loads(capsys.readouterr().out)[0]["domain"] == "example.com"


def test_email_results_are_saved_and_compared(monkeypatch, tmp_path, capsys):
    sites = ["a", "b"]

    async def run_site(site, email, client, out):
        out.append({"name": site, "domain": f"{site}.test", "exists": True, "rateLimit": False})

    monkeypatch.setattr(osint, "DB_PATH", tmp_path / "cli.db")
    monkeypatch.setattr(email_lookup, "import_submodules", lambda package: {})
    monkeypatch.setattr(email_lookup, "get_functions", lambda modules: list(sites))
    monkeypatch.setattr(email_lookup, "launch_module", run_site)
    monkeypatch.setattr(email_lookup, "gravatar", lambda email: {"exists": False, "avatar_url": None})
    osint.main(["email", "x@example.com"])
    sites[:] = ["a", "c"]
    capsys.readouterr()
    osint.main(["email", "x@example.com"])
    out = capsys.readouterr().out
    assert "holehe: 1 new, 1 not seen since the last check" in out
    assert "  new: c" in out and "  not seen: b" in out


@pytest.mark.parametrize("argv", [["phone"], ["phone", "--file", "missing.txt"], []])
def test_missing_input_is_a_usage_error(argv):
    with pytest.raises(SystemExit) as stopped:
        osint.main(argv)
    assert stopped.value.code == 2
