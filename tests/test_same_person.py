import io

import pytest
from PIL import Image

from db import connect, init_db
from models import Profile
from scripts import evidence, same_person, username_findings


def picture(seed, size=200):
    image = Image.effect_noise((8, 8), 90) if seed is None else Image.new("L", (8, 8))
    if seed is not None:
        image.putdata([(i * i * seed + i * 37) % 256 for i in range(64)])
    out = io.BytesIO()
    image.resize((size, size), Image.Resampling.BICUBIC).convert("RGB").save(out, "JPEG")
    return out.getvalue()


def page(title="", description="", image="", body=""):
    return (f'<meta property="og:title" content="{title}"><meta content="{description}" property="og:description">'
            f'<meta property="og:image" content="{image}">{body}')


@pytest.fixture
def check(tmp_path, monkeypatch):
    init_db(tmp_path / "s.db")
    conn = connect(tmp_path / "s.db")
    conn.execute("INSERT INTO targets (id, platform, username, added_at) VALUES (1, 'instagram', 'Sam', 'x')")
    conn.execute("""INSERT INTO profile_snapshots (target_id, platform, username, display_name, bio, captured_at)
                    VALUES (1, 'instagram', 'Sam', 'Sam Jones 煜倩', 'I paint birds in the rain. hi@sam.test twitch.tv/sam', 'x')""")
    (tmp_path / "avatar_1_a.jpg").write_bytes(picture(3))

    def run(pages, images=None):
        monkeypatch.setattr(same_person, "_page", lambda url: pages(url) if callable(pages) else pages.get(url))
        monkeypatch.setattr(same_person, "_download", lambda url: (images or {}).get(url))
        urls = [] if callable(pages) else list(pages)
        evidence.record(conn, "username:sam", "maigret", [
            {"a": "username:sam", "relation": "claims handle on", "b": f"site:{u}", "status": "possible", "source": u} for u in urls])
        same_person.compare("sam", db=conn, folder=tmp_path)
        return {a["url"]: (a["same"], a["likely"], a["reasons"]) for a in username_findings.saved("sam", db=conn)["accounts"]}

    yield run
    conn.close()


def test_one_strong_sign_is_enough_and_a_name_alone_is_not(check):
    result = check({
        "https://www.instagram.com/sam/": None,
        "https://twitch.tv/sam": None,
        "https://a.test/sam": page(body='<a href="https:\\/\\/instagram.com\\/sam">me</a>'),
        "https://b.test/sam": page(body="write to hi@sam.test"),
        "https://c.test/sam": page(title="Sam Jones"),
        "https://d.test/sam": page(title="煜倩", description="I paint birds in the rain"),
        "https://e.test/sam": page(title="Roberta Smith"),
        "https://f.test/sam": page(body="instagram.com/sam.other instagram.com/samuel"),
    })
    assert result == {
        "https://www.instagram.com/sam/": (True, True, ["is one of your targets"]),
        "https://twitch.tv/sam": (True, True, ["is linked in their bio"]),
        "https://a.test/sam": (True, True, ["links to their Instagram"]),
        "https://b.test/sam": (True, True, ["shows the same email"]),
        "https://c.test/sam": (False, True, ["shows the same name"]),
        "https://d.test/sam": (True, True, ["has the same bio", "shows the same name"]),
        "https://e.test/sam": (False, False, []),
        "https://f.test/sam": (False, False, []),
    }


def test_the_same_picture_counts_unless_the_site_shows_it_for_everyone(check):
    urls = {"https://a.test/sam": page(image="https://cdn.test/small.jpg"), "https://b.test/sam": page(image="/other.jpg")}
    images = {"https://cdn.test/small.jpg": picture(3, 90), "https://b.test/other.jpg": picture(11)}
    result = check(urls, images)
    assert result["https://a.test/sam"][2] == ["same profile picture"]
    assert result["https://b.test/sam"][2] == []
    assert check(lambda url: page(image="https://cdn.test/small.jpg"), images)["https://a.test/sam"][2] == []


def test_their_list_of_links_speaks_for_the_accounts_on_it(check):
    result = check({
        "https://links.test/sam": page(body="instagram.com/sam music.test/sam"),
        "https://music.test/sam": page(body="games.test/sam"),
        "https://games.test/sam": None,
        "https://stranger.test/sam": page(body="links.test/sam"),
    })
    assert result["https://music.test/sam"][2] == ["is linked from their page on links.test"]
    assert result["https://games.test/sam"][0] is True
    assert result["https://stranger.test/sam"][0] is False


def test_payment_apps_are_never_opened(check):
    opened = []
    pages = {"https://account.venmo.com/u/sam": page(title="Sam Jones")}
    check(pages)
    check(lambda url: opened.append(url))
    assert opened == []


def test_the_apps_own_reader_is_used_for_tiktok(monkeypatch):
    class Reader:
        paid = False

        def get_profile(self, handle):
            if handle != "sam":
                raise RuntimeError("no such profile")
            return Profile("tiktok", "1", "sam", display_name='Sam "J"', bio="birds & rain")

    monkeypatch.setattr(same_person, "get_adapter", lambda *a: Reader())
    found = same_person._page("https://www.tiktok.com/@sam")
    assert same_person._meta(found, "og:title") == 'Sam "J"'
    assert same_person._meta(found, "og:description") == "birds & rain"
    assert same_person._page("https://www.tiktok.com/@nobody") is None


def test_two_addresses_of_one_page_become_one_account(check):
    same_page = page(body="instagram.com/sam")
    result = check({"https://tube.test/@sam": same_page, "https://tube.test/@sam/about": same_page})
    assert list(result.values()) == [(True, True, ["links to their Instagram"])]
