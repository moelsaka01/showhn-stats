import numpy as np
import pandas as pd
import pytest

from showhn import collect
from showhn.features import AI, OPEN_SOURCE, body, featurize, link_type
from showhn.stats import compare, holm, wilson


def fake_api(times, calls):
    """Mimics Algolia: silently truncates at 1,000 rows."""
    import urllib.parse as u
    def get(url):
        f = u.parse_qs(u.urlsplit(url).query)["numericFilters"][0]
        lo, hi = (int(x.split("=")[-1].split("<")[-1]) for x in f.split(","))
        hits = [t for t in times if lo <= t < hi][:1000]
        calls.append(len(hits))
        return {"nbHits": 7, "hits": [dict(objectID=str(t), created_at_i=t, title="Show HN: x", points=1,
                                           num_comments=0, author="secret", story_text="secret") for t in hits]}
    return get


def test_splitting_recovers_every_post_without_trusting_counts():
    times, calls = list(range(0, 50000, 7)), []          # 7,143 posts, far over the cap
    rows = collect.fetch(0, 50000, fake_api(times, calls))
    assert sorted(r["t"] for r in rows) == times
    assert len({r["id"] for r in rows}) == len(times)


def test_usernames_and_text_are_dropped():
    row = collect.fetch(0, 10, fake_api([1], []))[0]
    assert set(row) == {"id", "t", "title", "url", "points", "comments"}


def test_windows_tile_exactly():
    w = list(collect.windows(0, 100, 30))
    assert w == [(0, 30), (30, 60), (60, 90), (90, 100)]


def test_boundary_is_end_of_23_april_utc():
    assert pd.Timestamp(collect.BOUNDARY, unit="s", tz="UTC") == pd.Timestamp("2026-04-24", tz="UTC")


@pytest.mark.parametrize("t,want", [("Show HN: Foo", "Foo"), ("show hn - Foo", "Foo"), ("Show HN Foo", "Foo"),
                                    ("I made Show HN: Foo", "I made Show HN: Foo")])
def test_body(t, want):
    assert body(t) == want


@pytest.mark.parametrize("u,want", [("", "none"), ("https://github.com/a/b", "github"),
                                    ("https://a.github.io/b", "website"), ("https://notgithub.com", "website")])
def test_link(u, want):
    assert link_type(u) == want


@pytest.mark.parametrize("t,want", [("AI notes", 1), ("An LLM thing", 1), ("GPT-4 wrapper", 1), ("Claude Code tips", 1),
                                    ("Run ollama locally", 1), ("MCP server", 1), ("Email client", 0), ("Said the maid", 0),
                                    ("Dragging tiles", 0), ("rag doll physics", 0), ("Vibe-coded game", 1)])
def test_ai(t, want):
    assert bool(AI.search(t)) == bool(want)


@pytest.mark.parametrize("t,want", [("Open source CRM", 1), ("open-source CRM", 1), ("Opensource CRM", 1),
                                    ("Open sourced it", 1), ("Source of open data", 0)])
def test_open_source(t, want):
    assert bool(OPEN_SOURCE.search(t)) == bool(want)


def test_time_and_thresholds():
    t = int(pd.Timestamp("2026-04-20 00:30", tz="UTC").timestamp())      # a Monday
    d = featurize(pd.DataFrame(dict(title=["Show HN: a"] * 3, url=[""] * 3, t=[t] * 3, points=[9, 10, 50])))
    assert (d.dow == 0).all() and (d.hour == 0).all()
    assert d.y10.tolist() == [0, 1, 1] and d.y50.tolist() == [0, 0, 1]


def test_holm_known_values():
    assert np.allclose(holm([0.01, 0.04, 0.03, 0.005]), [0.03, 0.06, 0.06, 0.02])


def test_wilson_known_value():
    assert np.allclose(wilson(10, 100), (0.0552, 0.1744), atol=1e-3)


def test_clustered_interval_coverage():
    """95% intervals should cover the truth about 95% of the time, with shared day effects."""
    rng, hit, N = np.random.default_rng(1), 0, 400
    for _ in range(N):
        day = np.repeat(np.arange(120), 40)
        base = np.clip(0.2 + rng.normal(0, 0.05, 120), 0.01, 0.9)[day]
        g = rng.random(day.size) < 0.3
        y = rng.random(day.size) < base + 0.04 * g
        r = compare(y, g, day)
        hit += r["diff_lo"] <= 0.04 <= r["diff_hi"]
    assert 0.92 <= hit / N <= 0.98


def test_clustering_widens_interval_for_day_level_groups():
    rng = np.random.default_rng(2)
    day = np.repeat(np.arange(200), 50)
    y = rng.random(day.size) < np.clip(0.2 + rng.normal(0, 0.1, 200), 0.01, 0.9)[day]
    g = day % 7 == 0
    a, b = compare(y, g, day), compare(y, g, np.arange(day.size))
    assert a["diff_hi"] - a["diff_lo"] > 1.3 * (b["diff_hi"] - b["diff_lo"])


def test_rare_events_use_the_conservative_method():
    from scipy.stats import fisher_exact
    y = np.r_[np.ones(3), np.zeros(97), np.ones(300), np.zeros(9700)]
    g = np.r_[np.ones(100, bool), np.zeros(10000, bool)]
    r = compare(y, g, np.arange(y.size) % 40)
    assert r["small"] and r["p"] >= fisher_exact([[3, 97], [300, 9700]])[1] - 1e-12
    zero = compare(np.r_[np.zeros(100), y[100:]], g, np.arange(y.size) % 40)
    assert zero["diff_hi"] > 0 and zero["p"] > 0.05           # 0 of 100 at a 3% base rate proves little


def test_adjusted_recovers_known_effects():
    from showhn.stats import adjusted
    rng = np.random.default_rng(3)
    a = rng.random(60000) < 0.4
    b = rng.random(60000) < np.where(a, 0.8, 0.2)              # b is confounded with a
    y = rng.random(60000) < 0.1 + 0.05 * a
    est = adjusted(y, np.c_[a, b], np.arange(60000) % 200)
    assert est[0, 1] < 0.05 < est[0, 2] and est[1, 1] < 0 < est[1, 2]


def test_ten_claims_at_most_with_unique_ids():
    from showhn.claims import CLAIMS
    assert len(CLAIMS) <= 10 and len({c["id"] for c in CLAIMS}) == len(CLAIMS)


def test_model_scores_zero_skill_when_it_is_the_base_rate():
    from showhn.model import evaluate
    rng = np.random.default_rng(4)
    y = rng.random(5000) < 0.1
    r = evaluate(y, np.full(5000, 0.1) + rng.normal(0, 1e-9, 5000), 0.1, np.arange(5000) % 50, reps=50)
    assert abs(r["brier_skill"][0]) < 1e-6 and 0.4 < r["auc"][0] < 0.6
