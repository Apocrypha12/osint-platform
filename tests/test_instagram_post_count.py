from types import SimpleNamespace

import requests

from adapters import instagram
from adapters.instagram import InstagramAdapter

PAGE = '<meta property="og:description" content="9,201 Followers, 1,810 Following, 1,032 Posts - x (@a)">'


def count(mediacount):
    return InstagramAdapter._post_count(SimpleNamespace(mediacount=mediacount, username="a"))


def test_library_count_wins(monkeypatch):
    monkeypatch.setattr(instagram, "fetch", lambda *a: (_ for _ in ()).throw(AssertionError("no request expected")))
    assert count(0) == 0


def test_falls_back_to_public_page(monkeypatch):
    monkeypatch.setattr(instagram, "fetch", lambda *a: SimpleNamespace(text=PAGE))
    assert count(None) == 1032


def test_page_failure_leaves_count_unknown(monkeypatch):
    def fail(*a):
        raise requests.ConnectionError()

    monkeypatch.setattr(instagram, "fetch", fail)
    assert count(None) is None
