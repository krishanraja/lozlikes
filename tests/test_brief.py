"""The occasion at the top of the brief, and every observation in it."""
import datetime as dt
import json

import pytest

from lozlikes import cli, render
from lozlikes.points import PointError

from .helpers import edge, point, repo

OCC = {"name": "A birthday", "updated": "2026-12-01", "until": "2026-12-25", "evidence": "a test",
       "situation": ["She opens it at home."], "must": ["Be light."], "ask": "Plan the day.",
       "shortlist": [{"idea": "idea-one", "note": "The lead."}],
       "shops": [{"name": "A shop", "for": "Maps", "checked": "2026-12-01"}]}


def _setup(tmp_path, occ):
    root = repo(tmp_path, points=[point("p-one")], entities=[{"id": "brand:one", "label": "One"}],
                edges=[edge("person:loz", "likes", "brand:one")],
                ideas=[{"id": "idea-one", "idea": "One thing", "links": ["brand:one"], "band": "small",
                        "added": "2026-12-01", "by": "test"}])
    (root / "data" / "occasion.json").write_text(json.dumps(occ))
    return root


def test_the_occasion_leads_the_brief_until_it_has_passed(tmp_path):
    root = _setup(tmp_path, OCC)
    _, _, _, ideas = cli.load_all(root)
    occ = cli.load_occasion(root, ideas)
    before = "\n".join(render.occasion_md(occ, ideas, dt.date(2026, 12, 20)))
    assert "Right now: A birthday" in before and "One thing" in before and "Plan the day." in before
    assert render.occasion_md(occ, ideas, dt.date(2026, 12, 26)) == []


def test_an_occasion_naming_an_unknown_idea_is_refused(tmp_path):
    root = _setup(tmp_path, {**OCC, "shortlist": [{"idea": "no-such-idea", "note": "x"}]})
    with pytest.raises(PointError, match="unknown idea"):
        cli.load_all(root)


def test_an_occasion_with_an_unknown_field_is_refused(tmp_path):
    root = _setup(tmp_path, {**OCC, "budget_gbp": 300})
    with pytest.raises(PointError, match="unknown fields"):
        cli.load_all(root)


def test_every_observation_reaches_the_brief(tmp_path):
    root = _setup(tmp_path, OCC)
    cfg, pts, _, _ = cli.load_all(root)
    text = "\n".join(render.observations_md(pts, cfg["sources"]))
    assert "- p-one" in text
