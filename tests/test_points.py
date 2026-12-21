import datetime as dt
import json

import pytest

from lozlikes import points
from lozlikes.points import FACETS, PointError, Rule, parse

from .conftest import ROOT

SOURCES = ["orb", "lozatron"]


def good(**over):
    raw = {"id": "orb-1", "observed": "2026-12-01", "source": "orb", "kind": "like",
           "text": "Loves linen", "facets": ["home"], "evidence": "orb note"}
    raw.update(over)
    return raw


def test_the_repository_data_is_valid(config):
    pts = points.load(ROOT / "data" / "points.jsonl", config["sources"])
    assert pts, "the seed points are missing"
    assert len({p.id for p in pts}) == len(pts)


@pytest.mark.parametrize("over, says", [
    ({"id": "Bad Id"}, "id"),
    ({"observed": "1 Dec"}, "observed"),
    ({"source": "gossip"}, "source"),
    ({"kind": "love"}, "kind"),
    ({"text": "  "}, "text"),
    ({"facets": ["linen"]}, "unknown facets"),
    ({"evidence": ""}, "evidence"),
    ({"confidence": 0}, "confidence"),
    ({"kind": "constraint"}, "rule"),
    ({"kind": "constraint", "rule": {"when": "food"}}, "then or exclude"),
])
def test_a_bad_point_is_refused_with_its_reason(over, says):
    with pytest.raises(PointError, match=says):
        parse(good(**over), SOURCES)


def test_a_repeated_id_is_refused(tmp_path):
    f = tmp_path / "p.jsonl"
    f.write_text(json.dumps(good()) + "\n" + json.dumps(good()) + "\n")
    with pytest.raises(PointError, match="twice"):
        points.load(f, SOURCES)


def test_append_is_idempotent(tmp_path):
    f = tmp_path / "p.jsonl"
    p = parse(good(), SOURCES)
    assert points.append(f, [p], []) == [p]
    existing = points.load(f, SOURCES)
    assert points.append(f, [p], existing) == []
    assert len(points.load(f, SOURCES)) == 1


def test_a_point_round_trips():
    raw = good(kind="constraint", rule={"when": "food", "then": "gluten_free"}, confidence=0.5)
    p = parse(raw, SOURCES)
    assert parse(p.to_json(), SOURCES) == p


def test_rules_block_what_they_should():
    gf = Rule(when="food", then="gluten_free")
    assert gf.blocks(["food", "new_york"])
    assert not gf.blocks(["food", "gluten_free"])
    assert not gf.blocks(["books"])
    assert Rule(exclude=("drink",)).blocks(["drink", "australia"])


def test_no_em_or_en_dashes_in_the_data():
    for name in ("points.jsonl", "candidates.json"):
        text = (ROOT / "data" / name).read_text()
        assert "\u2014" not in text and "\u2013" not in text, name


def test_facet_labels_exist_for_every_facet():
    assert all(label.strip() for label in FACETS.values())


def test_music_facet_exists():
    assert FACETS["music"] == "Music and records"
