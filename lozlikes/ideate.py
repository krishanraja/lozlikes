"""Ideation: what the graph says to give her, and what to find out next.

Four outputs, all from the graph, all explained:

  ideas      concrete gifts (data/ideas.jsonl), each linked to the nodes it
             draws on, ranked by their affinity to her, rules applied first
  seeds      directions not yet turned into a gift: lookalikes (near her in
             the graph but never named by her), bridges (an attribute she
             loves carried into a category she loves, where nothing she likes
             combines them yet) and themes (attributes her likes share)
  expand     the high-affinity things the graph knows least about, for the
             weekly session to research
  questions  what only Krish can tell it, so the next note does the most good

The weekly session turns the best seeds into new ideas and researches the
expand list, so each week's graph ideates better than the last.
"""
from __future__ import annotations

import datetime as dt
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .graph import ATTRIBUTE_TYPES, GIFTABLE_TYPES, LOZ, Graph, direct, themes
from .points import PointError, parse_date, read_jsonl

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")
BANDS = ("small", "medium", "big")
# Which attributes can sensibly carry into which categories. A colour can be
# worn or lived with; a material is made into things, not into music.
BRIDGE_INTO = {
    "colour": {"category:fashion", "category:homewares", "category:decor", "category:jewellery", "category:stationery"},
    "material": {"category:homewares", "category:decor", "category:jewellery", "category:stationery"},
    "style": None,  # any category
    "era": None,
    "place": {"category:experience", "category:food", "category:drink", "category:travel", "category:fashion", "category:music"},
}
BRIDGE_ATTRS = tuple(BRIDGE_INTO)


@dataclass(frozen=True)
class Idea:
    id: str
    idea: str
    links: tuple[str, ...]
    band: str
    added: dt.date
    by: str
    note: str = ""
    url: str = ""


def load_ideas(root: Path, g: Graph) -> list[Idea]:
    out: list[Idea] = []
    seen: set[str] = set()
    for n, raw in read_jsonl(root / "data" / "ideas.jsonl"):
        where = f"ideas.jsonl:{n}"
        iid = str(raw.get("id", ""))
        if not ID_RE.match(iid) or iid in seen:
            raise PointError(f"{where}: id {iid!r} is malformed or repeated")
        seen.add(iid)
        text = str(raw.get("idea", "")).strip()
        if not text:
            raise PointError(f"{where}: {iid}: idea is empty")
        links = raw.get("links", [])
        if not isinstance(links, list) or not links:
            raise PointError(f"{where}: {iid}: links must name at least one node")
        bad = [x for x in links if x not in g.entities or x == LOZ]
        if bad:
            raise PointError(f"{where}: {iid}: links {bad} are not nodes in the graph")
        band = str(raw.get("band", ""))
        if band not in BANDS:
            raise PointError(f"{where}: {iid}: band must be one of {BANDS}")
        url = str(raw.get("url", "")).strip()
        if url and not url.startswith("https://"):
            raise PointError(f"{where}: {iid}: url must be https")
        extra = set(raw) - {"id", "idea", "links", "band", "added", "by", "note", "url"}
        if extra:
            raise PointError(f"{where}: {iid}: unknown fields {sorted(extra)}")
        out.append(Idea(iid, text, tuple(dict.fromkeys(links)), band,
                        parse_date(raw.get("added"), f"{where} {iid} added"),
                        str(raw.get("by", "")).strip() or "unknown", str(raw.get("note", "")).strip(), url))
    return out


def rules(g: Graph) -> list[tuple[str, str, str]]:
    """(category, what it needs, why) for every `needs` edge from her."""
    out = []
    for e in g.edges:
        if e.src == LOZ and e.rel == "needs":
            why = g.points[e.evidence[0]].text if e.basis == "observed" else e.evidence[0]
            out.append((e.scope, e.dst, why))
    return out


def blocked(idea: Idea, g: Graph) -> list[str]:
    reasons = []
    for scope, need, why in rules(g):
        if scope in idea.links and need not in idea.links:
            reasons.append(why)
    disliked = {e.dst for e in g.edges if e.src == LOZ and e.rel == "dislikes"}
    for nid in idea.links:
        if nid in disliked:
            reasons.append(f"she does not like {g.label(nid)}")
    return reasons


@dataclass
class Ranked:
    idea: Idea
    score: float
    drivers: list[tuple[str, float]]


def _score(idea: Idea, aff: dict[str, float], used: dict[str, int], diversity: float) -> tuple[float, list[tuple[str, float]]]:
    parts = []
    for nid in idea.links:
        a = aff.get(nid, 0.0)
        if a > 0:
            a *= (1.0 - diversity) ** used.get(nid, 0)
        parts.append((nid, a))
    norm = math.sqrt(len(idea.links))
    drivers = sorted(((n, a / norm) for n, a in parts if a), key=lambda x: (-x[1], x[0]))
    return sum(a for _, a in parts) / norm, drivers


def rank_ideas(ideas: list[Idea], g: Graph, aff: dict[str, float], top: int, diversity: float) -> tuple[list[Ranked], list[tuple[Idea, list[str]]]]:
    allowed, ruled_out = [], []
    for i in ideas:
        why = blocked(i, g)
        (ruled_out.append((i, why)) if why else allowed.append(i))
    picked: list[Ranked] = []
    used: dict[str, int] = {}
    pool = sorted(allowed, key=lambda i: i.id)
    while pool and len(picked) < top:
        scored = [(i, *_score(i, aff, used, diversity)) for i in pool]
        best = max(scored, key=lambda x: round(x[1], 9))  # pool is sorted, so ties go to the first id
        if best[1] <= 0:
            break
        picked.append(Ranked(best[0], best[1], best[2]))
        for nid in best[0].links:
            used[nid] = used.get(nid, 0) + 1
        pool.remove(best[0])
    return picked, ruled_out


@dataclass
class Seed:
    kind: str  # lookalike | bridge | cross | theme
    text: str
    nodes: tuple[str, ...]
    score: float


def _covered(ideas: list[Idea]) -> set[frozenset[str]]:
    return {frozenset(i.links) for i in ideas}


def seeds(g: Graph, aff: dict[str, float], ideas: list[Idea], limit: int = 12) -> list[Seed]:
    liked = direct(g)
    idea_nodes = {n for i in ideas for n in i.links}
    out: list[Seed] = []

    # Lookalikes: never named by her, not yet in an idea, and either researched
    # as similar to something she likes, or sharing a quality with it. A maker
    # or an album is a parent, not a lookalike, so `by` and `part_of` do not count.
    for nid, ent in g.entities.items():
        if ent.type not in GIFTABLE_TYPES or nid in liked or nid in idea_nodes or aff.get(nid, 0) <= 0:
            continue
        similar = sorted({m for e, m in g.neighbours(nid) if m in liked and e.rel == "similar_to"})
        if similar:
            out.append(Seed("lookalike", f"{ent.label}: like {', '.join(g.label(v) for v in similar)}",
                            (nid, *similar), aff[nid]))
            continue
        attrs = {m for e, m in g.neighbours(nid) if g.entities[m].type in ("material", "colour", "style", "era")
                 and e.rel in ("has", "relates_to")}
        shared = sorted({x for a in attrs for e, x in g.neighbours(a) if x in liked and x != nid
                         and g.entities[x].type in GIFTABLE_TYPES})
        if shared:
            out.append(Seed("lookalike", f"{ent.label}: shares {', '.join(sorted(g.label(a) for a in attrs))} "
                            f"with {', '.join(g.label(v) for v in shared)}", (nid, *shared), aff[nid] * 0.8))

    # Bridges: an attribute she loves carried into a category she loves, where
    # nothing she likes already has both.
    cats = [n for n, e in g.entities.items() if e.type == "category" and aff.get(n, 0) > 0]
    attrs = [n for n, e in g.entities.items() if e.type in BRIDGE_ATTRS and aff.get(n, 0) > 0 and n != LOZ]
    members: dict[str, set[str]] = {}
    for e in g.edges:
        if e.rel in ("is_a", "has", "from", "relates_to", "by"):
            members.setdefault(e.dst, set()).add(e.src)
    linked = {frozenset((e.src, e.dst)) for e in g.edges}
    for c in cats:
        for a in attrs:
            allowed = BRIDGE_INTO[g.entities[a].type]
            if allowed is not None and c not in allowed:
                continue
            if frozenset((c, a)) in linked:
                continue  # the attribute already lives in that category
            both = members.get(c, set()) & members.get(a, set())
            if both & set(liked):
                continue
            out.append(Seed("bridge", f"{g.label(c)} in {g.label(a)}", (c, a), aff[c] * aff[a]))

    # Crossovers: two things she likes that share a theme, made into one gift
    # (a coloured glass disco ball). The strongest ideas often sit here.
    th = themes(g, aff)
    for nid, support, a in th:
        for i, x in enumerate(support):
            for y in support[i + 1:]:
                out.append(Seed("cross", f"{g.label(x)} with {g.label(y)} (both {g.label(nid)})",
                                (x, y, nid), aff.get(x, 0) * aff.get(y, 0) * (1 + a)))

    # Themes: attributes two or more of her likes share.
    for nid, support, a in th:
        out.append(Seed("theme", f"{g.label(nid)}: {', '.join(g.label(s) for s in support)}",
                        (nid, *support), a * len(support)))

    covered = _covered(ideas)
    out = [s for s in out if not any(frozenset(s.nodes[:2]) <= c for c in covered)]
    out.sort(key=lambda s: (-s.score, s.kind, s.text))
    # At most a third of the list from any one kind, and no node more than twice.
    picked: list[Seed] = []
    per_kind: dict[str, int] = {}
    per_node: dict[str, int] = {}
    for s in out:
        if per_kind.get(s.kind, 0) >= max(2, limit // 3 + 1):
            continue
        if any(per_node.get(n, 0) >= 2 for n in s.nodes[:2]):
            continue
        picked.append(s)
        per_kind[s.kind] = per_kind.get(s.kind, 0) + 1
        for n in s.nodes[:2]:
            per_node[n] = per_node.get(n, 0) + 1
        if len(picked) >= limit:
            break
    return picked


def expand_next(g: Graph, aff: dict[str, float], limit: int = 5) -> list[tuple[str, int, float]]:
    """High-affinity giftable things with the fewest known links, for the weekly research pass."""
    out = []
    for nid, ent in g.entities.items():
        if ent.type not in GIFTABLE_TYPES or aff.get(nid, 0) <= 0:
            continue
        known = sum(1 for e, _ in g.neighbours(nid) if not (e.src == LOZ and e.dst == nid))
        out.append((nid, known, aff[nid] / (1 + known)))
    out.sort(key=lambda x: (-x[2], x[0]))
    return out[:limit]


def questions(g: Graph, aff: dict[str, float], limit: int = 6) -> list[str]:
    """What only Krish can answer, strongest first."""
    out: list[tuple[float, str]] = []
    # Something strong in the graph that rests on a guess or a low-confidence note.
    for e in g.edges:
        if e.src != LOZ or e.rel == "needs":
            continue
        shaky = e.basis == "inferred" or e.confidence < 0.8
        if shaky and aff.get(e.dst, 0) > 0.05:
            out.append((aff[e.dst], f"Is this right: {g.label(e.dst)}? It rests on {e.basis} evidence at confidence {e.confidence:.1f}."))
    # Categories she clearly likes where only one thing is known.
    liked = set(direct(g, ("likes",)))
    for c, ent in g.entities.items():
        if ent.type != "category":
            continue
        inside = [e.src for e in g.edges if e.rel == "is_a" and e.dst == c and e.src in liked]
        if len(inside) == 1:
            out.append((aff.get(c, 0) * 0.9, f"{ent.label}: what else does she love, beyond {g.label(inside[0])}? One she would never choose helps too."))
    out.sort(key=lambda x: (-x[0], x[1]))
    seen, result = set(), []
    for _, q in out:
        if q not in seen:
            seen.add(q)
            result.append(q)
        if len(result) >= limit:
            break
    return result
