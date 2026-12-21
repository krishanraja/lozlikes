import datetime as dt

from lozlikes import model
from lozlikes.model import Candidate, build_profile, rank
from lozlikes.points import parse

from .conftest import ROOT

TODAY = dt.date(2026, 12, 21)


def cfg():
    return {"half_life_days": 365, "sources": {"orb": {"weight": 1.0}, "lozatron": {"weight": 0.2}}}


def pt(pid, source="orb", kind="like", facets=("home",), observed="2026-12-01", **kw):
    raw = {"id": f"pt-{pid}", "observed": observed, "source": source, "kind": kind, "text": pid,
           "facets": list(facets), "evidence": "test", **kw}
    return parse(raw, ["orb", "lozatron"])


def test_source_weight_sets_how_hard_a_point_pulls():
    prof = build_profile([pt("a", facets=("home",)), pt("b", source="lozatron", facets=("books",))], cfg(), TODAY)
    assert prof.weights["home"] > 4 * prof.weights["books"]


def test_old_likes_fade_but_facts_do_not():
    old = dt.date(2025, 12, 21)
    prof = build_profile([pt("a", observed=old.isoformat()), pt("b", kind="fact", facets=("books",), observed=old.isoformat())], cfg(), TODAY)
    assert abs(prof.weights["home"] - 0.5) < 1e-9
    assert abs(prof.weights["books"] - 0.3) < 1e-9


def test_a_dislike_pushes_a_facet_down():
    prof = build_profile([pt("a"), pt("b", kind="dislike")], cfg(), TODAY)
    assert prof.weights["home"] == 0


def test_a_constraint_rules_a_gift_out_and_says_which():
    rule = pt("gf", kind="constraint", facets=("food",), rule={"when": "food", "then": "gluten_free"})
    prof = build_profile([rule, pt("a", facets=("food",))], cfg(), TODAY)
    ok = Candidate("ok", "gf dinner", ("food", "gluten_free"), "medium")
    bad = Candidate("bad", "pastries", ("food",), "small")
    picked, filtered = rank([ok, bad], prof, 5, 0.5)
    assert [r.candidate.id for r in picked] == ["ok"]
    assert filtered == [(bad, ["pt-gf"])]


def test_a_gift_about_everything_does_not_beat_one_that_is_exactly_her():
    prof = build_profile([pt("a", facets=("home", "design"))], cfg(), TODAY)
    exact = Candidate("exact", "x", ("home", "design"), "small")
    vague = Candidate("vague", "y", ("home", "design", "books", "travel", "drink", "food"), "small")
    picked, _ = rank([vague, exact], prof, 2, 0.0)
    assert picked[0].candidate.id == "exact"


def test_diversity_stops_the_list_repeating_one_facet():
    prof = build_profile([pt("a", facets=("home",)), pt("b", facets=("books",), confidence=0.6)], cfg(), TODAY)
    h1 = Candidate("h1", "lamp", ("home",), "small")
    h2 = Candidate("h2", "rug", ("home",), "small")
    b1 = Candidate("b1", "novel", ("books",), "small")
    picked, _ = rank([h1, h2, b1], prof, 2, 0.5)
    assert [r.candidate.id for r in picked] == ["h1", "b1"]
    picked, _ = rank([h1, h2, b1], prof, 2, 0.0)
    assert [r.candidate.id for r in picked] == ["h1", "h2"]


def test_the_ranking_is_the_same_every_run(config):
    from lozlikes import points
    pts = points.load(ROOT / "data" / "points.jsonl", config["sources"])
    cands = model.load_candidates(ROOT / "data" / "candidates.json")
    runs = [[r.candidate.id for r in rank(cands, build_profile(pts, config, TODAY), 12, 0.5)[0]] for _ in range(3)]
    assert runs[0] == runs[1] == runs[2] and runs[0]


def test_the_seed_data_rules_out_the_gluten_gift(config):
    from lozlikes import points
    pts = points.load(ROOT / "data" / "points.jsonl", config["sources"])
    cands = model.load_candidates(ROOT / "data" / "candidates.json")
    _, filtered = rank(cands, build_profile(pts, config, TODAY), 12, 0.5)
    assert "nyc-bakery" in {c.id for c, _ in filtered}
