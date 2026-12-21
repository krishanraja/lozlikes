from lozlikes import cli, graph, ideate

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


def test_a_crossover_seed_combines_two_likes_that_share_a_theme(tmp_path):
    root = repo(tmp_path, [point("p-one")],
                [ent("object:disco-ball", "Disco ball"), ent("material:glass", "Coloured glass"), ent("category:decor", "Decor")],
                [edge(LOZ, "likes", "object:disco-ball"), edge(LOZ, "likes", "material:glass"),
                 edge("object:disco-ball", "is_a", "category:decor"), edge("material:glass", "relates_to", "category:decor")])
    g, ideas, aff = loaded(root)
    texts = [s.text for s in ideate.seeds(g, aff, ideas) if s.kind == "cross"]
    assert texts == ["Coloured glass with Disco ball (both Decor)"]


def test_a_seed_an_idea_already_covers_is_dropped(tmp_path):
    root = repo(tmp_path, [point("p-one")],
                [ent("object:a"), ent("material:b"), ent("category:decor")],
                [edge(LOZ, "likes", "object:a"), edge(LOZ, "likes", "material:b"),
                 edge("object:a", "is_a", "category:decor"), edge("material:b", "relates_to", "category:decor")],
                [idea("both", ["material:b", "object:a", "category:decor"])])
    g, ideas, aff = loaded(root)
    assert not [s for s in ideate.seeds(g, aff, ideas) if s.kind == "cross"]


def test_a_material_never_bridges_into_music(tmp_path):
    root = repo(tmp_path, [point("p-one")],
                [ent("material:steel"), ent("category:music"), ent("category:homewares"), ent("work:song")],
                [edge(LOZ, "likes", "material:steel"), edge(LOZ, "likes", "work:song"),
                 edge("work:song", "is_a", "category:music"), edge(LOZ, "likes", "category:homewares")])
    g, ideas, aff = loaded(root)
    bridges = [s.nodes for s in ideate.seeds(g, aff, ideas) if s.kind == "bridge"]
    assert ("category:homewares", "material:steel") in bridges
    assert ("category:music", "material:steel") not in bridges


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


def test_a_maker_is_not_a_lookalike_but_a_similar_brand_is(tmp_path):
    root = repo(tmp_path, [point("p-one")],
                [ent("food:choc", "Choc"), ent("brand:maker", "Maker"), ent("brand:a", "A"), ent("brand:twin", "Twin")],
                [edge(LOZ, "likes", "food:choc"), edge("food:choc", "by", "brand:maker"),
                 edge(LOZ, "likes", "brand:a"),
                 edge("brand:a", "similar_to", "brand:twin", basis="researched", evidence=("https://example.com",))])
    g, ideas, aff = loaded(root)
    looks = [s.text for s in ideate.seeds(g, aff, ideas) if s.kind == "lookalike"]
    assert looks == ["Twin: like A"]
