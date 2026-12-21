import pytest

from lozlikes import cli, graph
from lozlikes.points import PointError

from .conftest import ROOT
from .helpers import edge, ent, point, repo

LOZ = "person:loz"


def load(root):
    _, _, g, _ = cli.load_all(root)
    return g


def test_the_repository_graph_loads(config):
    g = load(ROOT)
    assert LOZ in g.entities and len(g.edges) > 10


@pytest.mark.parametrize("bad, says", [
    (edge(LOZ, "likes", "brand:nope"), "not in entities"),
    (edge(LOZ, "adores", "brand:a"), "rel must be"),
    (edge(LOZ, "likes", "brand:a", basis="vibes"), "basis must be"),
    (edge(LOZ, "likes", "brand:a", evidence=("p-missing",)), "not found"),
    (edge(LOZ, "likes", "brand:a", basis="researched", evidence=("a blog",)), "https URL"),
    (edge("brand:a", "likes", "brand:b"), "start at person:loz"),
    (edge(LOZ, "needs", "brand:a"), "scope"),
    (edge("brand:a", "is_a", "brand:b", scope="brand:b"), "only a needs edge"),
    (edge(LOZ, "likes", "brand:a", context="brand:nope"), "context"),
    (edge("brand:a", "is_a", "brand:b", context="brand:b"), "only a likes or dislikes"),
    (edge("brand:a", "signals", "brand:b", basis="interpreted", evidence=("x",)), "portrait"),
])
def test_a_bad_link_is_refused_with_its_reason(tmp_path, bad, says):
    root = repo(tmp_path, [point("p-one")], [ent("brand:a"), ent("brand:b")], [bad])
    with pytest.raises(PointError, match=says):
        load(root)


def test_a_node_with_an_unknown_type_is_refused(tmp_path):
    root = repo(tmp_path, [point("p-one")], [ent("vibe:sunny")])
    with pytest.raises(PointError, match="type"):
        load(root)


def test_a_repeated_link_is_refused(tmp_path):
    e = edge(LOZ, "likes", "brand:a")
    root = repo(tmp_path, [point("p-one")], [ent("brand:a")], [e, e])
    with pytest.raises(PointError, match="twice"):
        load(root)


def test_her_own_words_outweigh_a_low_trust_source(tmp_path):
    root = repo(tmp_path, [point("p-one"), point("p-two", source="lozatron")],
                [ent("brand:a"), ent("brand:b")],
                [edge(LOZ, "likes", "brand:a"), edge(LOZ, "likes", "brand:b", evidence=("p-two",))])
    aff = graph.affinity(load(root))
    assert aff["brand:a"] > 3 * aff["brand:b"]


def test_a_shared_attribute_makes_a_lookalike(tmp_path):
    # She likes A. A and C are both from Paris. B is unconnected. C should score, B should not.
    root = repo(tmp_path, [point("p-one")],
                [ent("brand:a"), ent("brand:b"), ent("brand:c"), ent("place:paris")],
                [edge(LOZ, "likes", "brand:a"),
                 edge("brand:a", "from", "place:paris"),
                 edge("brand:c", "from", "place:paris", basis="researched", evidence=("https://example.com",))])
    aff = graph.affinity(load(root))
    assert aff["brand:c"] > 0 and aff.get("brand:b", 0) == 0
    assert aff["brand:a"] > aff["place:paris"] > aff["brand:c"]


def test_a_dislike_pushes_its_neighbours_down(tmp_path):
    ents = [ent("brand:a"), ent("brand:b"), ent("style:loud"), ent("brand:c")]
    base = [edge(LOZ, "likes", "brand:a"), edge("brand:a", "has", "style:loud"),
            edge("brand:c", "has", "style:loud", basis="inferred", evidence=("same style",))]
    a1 = graph.affinity(load(repo(tmp_path / "x", [point("p-one")], ents, base)))
    a2 = graph.affinity(load(repo(tmp_path / "y", [point("p-one")], ents, base + [edge(LOZ, "dislikes", "brand:c")])))
    assert a2["brand:c"] < 0 < a1["brand:c"]
    assert a2["style:loud"] < a1["style:loud"]


def test_affinity_is_the_same_every_run(config):
    g = load(ROOT)
    assert graph.affinity(g) == graph.affinity(g)


def test_themes_are_carried_by_things_not_attributes(tmp_path):
    root = repo(tmp_path, [point("p-one")],
                [ent("object:a"), ent("work:b"), ent("era:1970s"), ent("colour:green"), ent("material:glass")],
                [edge(LOZ, "likes", "object:a"), edge(LOZ, "likes", "work:b"), edge(LOZ, "likes", "colour:green"),
                 edge(LOZ, "likes", "material:glass"),
                 edge("object:a", "has", "era:1970s"), edge("work:b", "has", "era:1970s"),
                 edge("material:glass", "has", "colour:green")])
    g = load(root)
    th = {nid: support for nid, support, _ in graph.themes(g, graph.affinity(g))}
    assert th == {"era:1970s": ["object:a", "work:b"]}


def test_merge_adds_evidence_to_an_existing_link_once(tmp_path):
    root = repo(tmp_path, [point("p-one"), point("p-two")], [ent("brand:a")], [edge(LOZ, "likes", "brand:a")])
    path = root / "data" / "graph" / "edges.jsonl"
    new = [edge(LOZ, "likes", "brand:a", evidence=("p-two",))]
    assert graph.merge_edges(path, new) == (0, 1)
    assert graph.merge_edges(path, new) == (0, 0)
    g = load(root)
    assert g.edges[0].evidence == ("p-one", "p-two")


def test_a_portrait_signal_must_start_at_something_known_about_her(tmp_path):
    ents = [ent("brand:a"), ent("brand:b"), ent("portrait:p")]
    ok = [edge(LOZ, "likes", "brand:a"),
          edge("brand:a", "signals", "portrait:p", basis="interpreted", evidence=("because",))]
    load(repo(tmp_path / "ok", [point("p-one")], ents, ok))
    bad = ok + [edge("brand:b", "signals", "portrait:p", basis="interpreted", evidence=("because",))]
    with pytest.raises(PointError, match="not something known about her"):
        load(repo(tmp_path / "bad", [point("p-one")], ents, bad))


def test_a_signal_carries_its_reasoning_not_an_observation(tmp_path):
    ents = [ent("brand:a"), ent("portrait:p")]
    bad = [edge(LOZ, "likes", "brand:a"), edge("brand:a", "signals", "portrait:p")]
    with pytest.raises(PointError, match="interpreted"):
        load(repo(tmp_path, [point("p-one")], ents, bad))
