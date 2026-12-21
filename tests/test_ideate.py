from lozlikes import cli, graph, ideate, portrait

from .conftest import ROOT
from .helpers import edge, ent, idea, point, repo

LOZ = "person:loz"


def loaded(root):
    _, _, g, ideas = cli.load_all(root)
    return g, ideas, graph.affinity(g)


def test_a_rule_rules_an_idea_out_and_says_why(tmp_path):
    root = repo(tmp_path, [point("p-one", text="No gluten")],
                [ent("category:food"), ent("diet:gluten-free")],
                [edge(LOZ, "needs", "diet:gluten-free", scope="category:food"),
                 edge(LOZ, "likes", "category:food")],
                [idea("gf", ["category:food", "diet:gluten-free"]), idea("cake", ["category:food"])])
    g, ideas, aff = loaded(root)
    picked, out = ideate.rank_ideas(ideas, g, aff, 5, 0.5)
    assert [r.idea.id for r in picked] == ["gf"]
    assert [(i.id, why) for i, why in out] == [("cake", ["No gluten"])]


def test_an_idea_on_a_disliked_thing_is_ruled_out(tmp_path):
    root = repo(tmp_path, [point("p-one")], [ent("brand:a")], [edge(LOZ, "dislikes", "brand:a")],
                [idea("xx", ["brand:a"])])
    g, ideas, aff = loaded(root)
    picked, out = ideate.rank_ideas(ideas, g, aff, 5, 0.5)
    assert not picked and out[0][0].id == "xx"


def test_diversity_stops_the_list_repeating_one_node(tmp_path):
    root = repo(tmp_path, [point("p-one"), point("p-two", confidence=0.6)], [ent("brand:a"), ent("brand:b")],
                [edge(LOZ, "likes", "brand:a"), edge(LOZ, "likes", "brand:b", evidence=("p-two",))],
                [idea("a1", ["brand:a"]), idea("a2", ["brand:a"]), idea("b1", ["brand:b"])])
    g, ideas, aff = loaded(root)
    assert [r.idea.id for r in ideate.rank_ideas(ideas, g, aff, 2, 0.5)[0]] == ["a1", "b1"]
    assert [r.idea.id for r in ideate.rank_ideas(ideas, g, aff, 2, 0.0)[0]] == ["a1", "a2"]


def test_research_goes_to_strong_nodes_the_graph_knows_least_about(tmp_path):
    root = repo(tmp_path, [point("p-one")],
                [ent("brand:known"), ent("brand:bare"), ent("place:x"), ent("category:c")],
                [edge(LOZ, "likes", "brand:known"), edge(LOZ, "likes", "brand:bare"),
                 edge("brand:known", "from", "place:x"), edge("brand:known", "is_a", "category:c")])
    g, ideas, aff = loaded(root)
    assert ideate.expand_next(g, aff)[0][0] == "brand:bare"


def test_the_repository_ideas_rank_and_the_gluten_idea_is_ruled_out(config):
    g, ideas, aff = loaded(ROOT)
    picked, out = ideate.rank_ideas(ideas, g, aff, 12, 0.5)
    assert len(picked) == 12
    assert "nyc-bakery" in {i.id for i, _ in out}


def _portrait_repo(tmp_path, ideas, extra_edges=(), extra_ents=()):
    ents = [ent("brand:catbird", "Catbird"), ent("material:glass", "Coloured glass"), ent("colour:green", "Green"),
            ent("category:jewellery", "Jewellery"), ent("category:decor", "Decor"), ent("category:experience", "Experiences"),
            ent("portrait:style", "Considered style"), ent("portrait:light", "Light at home"), *extra_ents]
    edges = [edge(LOZ, "likes", "brand:catbird"), edge(LOZ, "likes", "material:glass"),
             edge(LOZ, "likes", "colour:green", context="material:glass"),
             edge("brand:catbird", "is_a", "category:jewellery"), edge("material:glass", "relates_to", "category:decor"),
             edge("brand:catbird", "signals", "portrait:style", basis="interpreted", evidence=("classic",)),
             edge("material:glass", "signals", "portrait:style", basis="interpreted", evidence=("considered",)),
             edge("material:glass", "signals", "portrait:light", basis="interpreted", evidence=("light",)),
             *extra_edges]
    root = repo(tmp_path, [point("p-one")], ents, edges, ideas)
    rows = [{"id": "portrait:style", "statement": "Considered", "confidence": 0.8, "implies": ["One classic done well"],
             "avoid": [], "added": "2026-12-01", "by": "test"},
            {"id": "portrait:light", "statement": "Light", "confidence": 0.5, "implies": ["An object that plays with light"],
             "avoid": [], "added": "2026-12-01", "by": "test"}]
    (root / "data" / "portrait.jsonl").write_text("".join(__import__("json").dumps(r) + "\n" for r in rows))
    return root


def test_the_green_catbird_piece_is_ruled_out_as_out_of_context(tmp_path):
    root = _portrait_repo(tmp_path, [idea("green-catbird", ["brand:catbird", "colour:green", "portrait:style"]),
                                     idea("catbird", ["brand:catbird", "portrait:style"])])
    g, ideas, aff = loaded(root)
    picked, out = ideate.rank_ideas(ideas, g, aff, 5, 0.5)
    assert [r.idea.id for r in picked] == ["catbird"]
    assert "out of context" in out[0][1][0] and "Coloured glass" in out[0][1][0]


def test_gluing_two_likes_into_one_object_is_a_mash_up(tmp_path):
    root = _portrait_repo(tmp_path, [idea("glass-catbird", ["brand:catbird", "material:glass", "portrait:style"]),
                                     idea("night", ["brand:catbird", "material:glass", "category:experience", "portrait:style"])])
    g, ideas, aff = loaded(root)
    picked, out = ideate.rank_ideas(ideas, g, aff, 5, 0.5)
    assert [r.idea.id for r in picked] == ["night"], "an experience may bring likes together; an object may not"
    assert out[0][1][0].startswith("mash-up")


def test_a_rejected_idea_stays_on_file_and_never_ranks(tmp_path):
    rej = dict(idea("nope", ["brand:catbird"]), rejected={"by": "Krish", "reason": "stupid"})
    root = _portrait_repo(tmp_path, [rej])
    g, ideas, aff = loaded(root)
    picked, out = ideate.rank_ideas(ideas, g, aff, 5, 0.5)
    assert not picked and out[0][1] == ["rejected by Krish: stupid"]


def test_once_a_portrait_exists_every_idea_must_serve_it(tmp_path):
    import pytest
    from lozlikes.points import PointError
    root = _portrait_repo(tmp_path, [idea("orphan", ["brand:catbird"])])
    with pytest.raises(PointError, match="serve her portrait"):
        loaded(root)


def test_a_statement_with_one_signal_is_a_hunch_and_becomes_a_question(tmp_path):
    root = _portrait_repo(tmp_path, [idea("catbird", ["brand:catbird", "portrait:style"])])
    g, ideas, aff = loaded(root)
    traits = {t.id: t for t in portrait.load(root, g)}
    assert not traits["portrait:style"].hunch(g) and traits["portrait:light"].hunch(g)
    assert "Is this her? Light" in ideate.questions(g, aff, list(traits.values()))
    serve = [s.text for s in ideate.seeds(g, aff, ideas, list(traits.values())) if s.kind == "serve"]
    assert serve == ["Considered style: One classic done well"], "a hunch is never a direction to serve"


def test_a_researched_twin_is_a_lookalike_and_a_maker_is_not(tmp_path):
    root = _portrait_repo(tmp_path, [idea("catbird", ["brand:catbird", "portrait:style"])],
                          extra_ents=[ent("brand:twin", "Twin"), ent("brand:maker", "Maker")],
                          extra_edges=[edge("brand:catbird", "similar_to", "brand:twin", basis="researched",
                                            evidence=("https://example.com",)),
                                       edge("material:glass", "by", "brand:maker", basis="inferred", evidence=("made by",))])
    g, ideas, aff = loaded(root)
    looks = [s.text for s in ideate.seeds(g, aff, ideas, portrait.load(root, g)) if s.kind == "lookalike"]
    assert looks == ["Twin: like Catbird"]
