import json

import pytest

from lozlikes import points
from lozlikes.points import PointError, parse

from .conftest import ROOT

SOURCES = ["orb", "lozatron"]


def good(**over):
    raw = {"id": "orb-1aa", "observed": "2026-12-01", "source": "orb", "kind": "like",
           "text": "Loves linen", "evidence": "orb note"}
    raw.update(over)
    return raw


def test_the_repository_observations_are_valid(config):
    pts = points.load(ROOT / "data" / "points.jsonl", config["sources"])
    assert pts and len({p.id for p in pts}) == len(pts)


@pytest.mark.parametrize("over, says", [
    ({"id": "Bad Id"}, "id"),
    ({"observed": "1 Dec"}, "date"),
    ({"source": "gossip"}, "source"),
    ({"kind": "love"}, "kind"),
    ({"text": "  "}, "text"),
    ({"evidence": ""}, "evidence"),
    ({"confidence": 0}, "confidence"),
    ({"facets": ["home"]}, "meaning belongs in data/graph"),
])
def test_a_bad_observation_is_refused_with_its_reason(over, says):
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
    assert points.append(f, [p], points.load(f, SOURCES)) == []
    assert len(points.load(f, SOURCES)) == 1


def test_an_observation_round_trips():
    p = parse(good(confidence=0.5), SOURCES)
    assert parse(p.to_json(), SOURCES) == p


def test_no_em_or_en_dashes_in_the_data():
    for path in [ROOT / "data" / "points.jsonl", ROOT / "data" / "ideas.jsonl",
                 ROOT / "data" / "graph" / "entities.jsonl", ROOT / "data" / "graph" / "edges.jsonl"]:
        text = path.read_text()
        assert "\u2014" not in text and "\u2013" not in text, path.name
