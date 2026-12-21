"""The graph of Loz: the things she likes, what those things are, and how they connect.

WHY A GRAPH

A list of likes answers "what has Krish noted". A graph answers "what else
would she love": Catbird is jewellery from Brooklyn, Chase is a 1978 disco
track, disco balls are 1970s too, so the 1970s is a theme she keeps returning
to without anyone saying so. Every new note adds a node and its links, every
weekly research pass adds what those things are and what they resemble, and
the ideas come from walking it. It gets more powerful with every edge.

THE SHAPE

Nodes (data/graph/entities.jsonl): `<type>:<slug>`, one of TYPES, with a label.
Edges (data/graph/edges.jsonl): src, rel, dst, basis, evidence, confidence,
added. How an edge is known is never hidden:

  observed    from an observation in data/points.jsonl (evidence: point ids)
  confirmed   Krish said so directly (evidence: a dated note of his ruling)
  researched  from a public source (evidence: at least one https URL)
  interpreted what a thing she likes says about her (a `signals` link into her
              portrait; evidence: the reasoning, in words)
  inferred    Claude's general knowledge (evidence: the reason, in words)

THE PORTRAIT

Likes are evidence; the portrait is the conclusion. A `portrait:` node is one
true-sounding thing about who she is ("considered, pared-back style"), held up
by `signals` links from the things she likes, each with its reasoning. Its
statement, confidence, what it implies for a gift and what to avoid live in
data/portrait.jsonl. Ideas must serve the portrait, so they come from who she
is, not from gluing two of her likes together.

CONTEXT

A like can hold in one context only: she likes green in coloured glass, which
says nothing about green jewellery. A `likes` link may carry `context` (a node
id), and an idea that uses the liked thing outside that context is ruled out.

AFFINITY

A personalised PageRank from Loz: a random walk that keeps returning to her,
across edges weighted by relation, basis, confidence and, for observed edges,
the trust of the source. A node's affinity is how much of that walk reaches
it. Something she said she likes scores high; something that shares two of
its attributes scores too, which is the lookalike. Dislikes subtract a walk
from what she dislikes. Deterministic: the same graph gives the same numbers.
"""
from __future__ import annotations

import datetime as dt
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from .points import Point, PointError, parse_confidence, parse_date, read_jsonl

LOZ = "person:loz"

TYPES = {
    "person": "Person",
    "brand": "Brand or maker",
    "object": "Kind of thing",
    "category": "Gift category",
    "material": "Material",
    "colour": "Colour",
    "style": "Style",
    "era": "Era",
    "place": "Place",
    "artist": "Artist",
    "work": "Song, album, book or film",
    "food": "Food or drink",
    "experience": "Experience",
    "event": "Event",
    "trait": "What she values",
    "interest": "Work interest",
    "diet": "Dietary need",
    "portrait": "Who she is",
}

# How strongly each relation carries affinity. `needs` is a rule, never a pull;
# `dislikes` pushes. Work interests pull weakly on purpose: Lozatron told us
# her business interests, not her gift ones.
REL_WEIGHT = {
    "likes": 1.0,
    "values": 0.8,
    "from": 0.6,
    "has": 0.6,
    "by": 0.6,
    "similar_to": 0.6,
    "is_a": 0.5,
    "part_of": 0.5,
    "lives_in": 0.5,
    "relates_to": 0.4,
    "signals": 0.7,
    "works_in": 0.3,
    "did": 0.3,
    "dislikes": 0.0,
    "needs": 0.0,
}
BASIS_WEIGHT = {"observed": 1.0, "confirmed": 1.0, "researched": 0.8, "interpreted": 0.7, "inferred": 0.6}
# Her own relations: an edge from her with one of these is something known about her directly.
HER_RELS = ("likes", "values", "from", "lives_in", "works_in", "did")

# Attribute-like types: a theme is one of these that two or more of her likes share.
ATTRIBUTE_TYPES = ("material", "colour", "style", "era", "place", "category", "trait", "artist")
# Things that can be given, or point at something that can.
GIFTABLE_TYPES = ("brand", "object", "work", "artist", "food", "experience", "material")
# What can carry a theme: the things themselves, and a style she named.
THING_TYPES = GIFTABLE_TYPES + ("style",)

ID_RE = re.compile(r"^([a-z]+):([a-z0-9][a-z0-9-]{0,60})$")
URL_RE = re.compile(r"^https://[^\s]+$")


@dataclass(frozen=True)
class Entity:
    id: str
    type: str
    label: str
    note: str = ""


@dataclass(frozen=True)
class Edge:
    src: str
    rel: str
    dst: str
    basis: str
    evidence: tuple[str, ...]
    confidence: float
    added: dt.date
    scope: str = ""  # for `needs`: the category the rule applies to
    context: str = ""  # for `likes`/`dislikes`: where the like holds

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.src, self.rel, self.dst)


@dataclass
class Graph:
    entities: dict[str, Entity]
    edges: list[Edge]
    points: dict[str, Point]
    source_weight: dict[str, float]
    strength: dict[tuple[str, str, str], float] = field(default_factory=dict)

    def label(self, nid: str) -> str:
        e = self.entities.get(nid)
        return e.label if e else nid

    def edges_from(self, nid: str) -> list[Edge]:
        return [e for e in self.edges if e.src == nid]

    def neighbours(self, nid: str) -> list[tuple[Edge, str]]:
        out = []
        for e in self.edges:
            if e.src == nid:
                out.append((e, e.dst))
            elif e.dst == nid:
                out.append((e, e.src))
        return out


def _parse_entity(raw: dict[str, Any], where: str) -> Entity:
    nid = str(raw.get("id", ""))
    m = ID_RE.match(nid)
    if not m:
        raise PointError(f"{where}: id {nid!r} must be <type>:<slug>, lowercase, digits and dashes")
    if m.group(1) not in TYPES:
        raise PointError(f"{where}: {nid}: type {m.group(1)!r} is not one of {sorted(TYPES)}")
    if raw.get("type", m.group(1)) != m.group(1):
        raise PointError(f"{where}: {nid}: type field disagrees with the id")
    label = str(raw.get("label", "")).strip()
    if not label:
        raise PointError(f"{where}: {nid}: label is empty")
    extra = set(raw) - {"id", "type", "label", "note"}
    if extra:
        raise PointError(f"{where}: {nid}: unknown fields {sorted(extra)}")
    return Entity(nid, m.group(1), label, str(raw.get("note", "")).strip())


def _parse_edge(raw: dict[str, Any], where: str, entities: dict[str, Entity], points: dict[str, Point]) -> Edge:
    src, rel, dst = (str(raw.get(k, "")) for k in ("src", "rel", "dst"))
    name = f"{where}: {src} {rel} {dst}"
    for nid in (src, dst):
        if nid not in entities:
            raise PointError(f"{name}: {nid!r} is not in entities.jsonl; add the node first")
    if src == dst:
        raise PointError(f"{name}: an edge needs two different nodes")
    if rel not in REL_WEIGHT:
        raise PointError(f"{name}: rel must be one of {sorted(REL_WEIGHT)}")
    basis = str(raw.get("basis", ""))
    if basis not in BASIS_WEIGHT:
        raise PointError(f"{name}: basis must be one of {sorted(BASIS_WEIGHT)}")
    evidence = raw.get("evidence", [])
    if isinstance(evidence, str):
        evidence = [evidence]
    if not isinstance(evidence, list) or not evidence or not all(isinstance(x, str) and x.strip() for x in evidence):
        raise PointError(f"{name}: evidence must be a non-empty list")
    if basis == "observed":
        missing = [x for x in evidence if x not in points]
        if missing:
            raise PointError(f"{name}: observed evidence must be point ids; not found: {missing}")
    if basis == "researched" and not any(URL_RE.match(x) for x in evidence):
        raise PointError(f"{name}: researched evidence needs at least one https URL")
    if rel in ("likes", "dislikes", "values", "needs", "lives_in", "works_in", "did") and src != LOZ:
        raise PointError(f"{name}: {rel} edges start at {LOZ}")
    scope = str(raw.get("scope", ""))
    if rel == "needs":
        if not scope or scope not in entities:
            raise PointError(f"{name}: a needs edge names the category it applies to in scope")
    elif scope:
        raise PointError(f"{name}: only a needs edge has a scope")
    context = str(raw.get("context", ""))
    if context:
        if rel not in ("likes", "dislikes"):
            raise PointError(f"{name}: only a likes or dislikes link has a context")
        if context not in entities:
            raise PointError(f"{name}: context {context!r} is not a node")
    if rel == "signals":
        if entities[dst].type != "portrait":
            raise PointError(f"{name}: a signals link points into her portrait (a portrait: node)")
        if basis not in ("interpreted", "confirmed"):
            raise PointError(f"{name}: a signals link is interpreted (with its reasoning) or confirmed by Krish")
    elif entities[dst].type == "portrait" or entities[src].type == "portrait":
        raise PointError(f"{name}: only signals links touch her portrait")
    extra = set(raw) - {"src", "rel", "dst", "basis", "evidence", "confidence", "added", "scope", "context"}
    if extra:
        raise PointError(f"{name}: unknown fields {sorted(extra)}")
    return Edge(src, rel, dst, basis, tuple(evidence), parse_confidence(raw.get("confidence"), name),
                parse_date(raw.get("added"), f"{name} added"), scope, context)


def load(root: Path, points: Iterable[Point], config: dict[str, Any]) -> Graph:
    pmap = {p.id: p for p in points}
    entities: dict[str, Entity] = {}
    epath = root / "data" / "graph" / "entities.jsonl"
    for n, raw in read_jsonl(epath):
        ent = _parse_entity(raw, f"entities.jsonl:{n}")
        if ent.id in entities:
            raise PointError(f"entities.jsonl:{n}: {ent.id} appears twice")
        entities[ent.id] = ent
    if LOZ not in entities:
        raise PointError(f"entities.jsonl: {LOZ} is missing")
    edges: list[Edge] = []
    seen: set[tuple[str, str, str]] = set()
    for n, raw in read_jsonl(root / "data" / "graph" / "edges.jsonl"):
        edge = _parse_edge(raw, f"edges.jsonl:{n}", entities, pmap)
        if edge.key in seen:
            raise PointError(f"edges.jsonl:{n}: {' '.join(edge.key)} appears twice; add evidence to the first")
        seen.add(edge.key)
        edges.append(edge)
    # A portrait is grounded in what is known about her: every signals link
    # starts at something she has a direct relation to.
    hers = {e.dst for e in edges if e.src == LOZ and e.rel in HER_RELS}
    for e in edges:
        if e.rel == "signals" and e.src not in hers:
            raise PointError(f"edges.jsonl: {e.src} signals {e.dst}: {e.src} is not something known about her directly")
    weights = {k: float(v["weight"]) for k, v in config["sources"].items()}
    g = Graph(entities, edges, pmap, weights)
    g.strength = {e.key: edge_strength(g, e) for e in edges}
    return g


def merge_edges(path: Path, new: Iterable[dict[str, Any]]) -> tuple[int, int]:
    """Add links, or add evidence to a link already on file. Idempotent. Returns (new links, grown links)."""
    import json

    rows = [r for _, r in read_jsonl(path)]
    index = {(r["src"], r["rel"], r["dst"]): r for r in rows}
    fresh = grown = 0
    for e in new:
        k = (e["src"], e["rel"], e["dst"])
        if k not in index:
            row = dict(e)
            rows.append(row)
            index[k] = row
            fresh += 1
            continue
        have = index[k].setdefault("evidence", [])
        extra = [x for x in e.get("evidence", []) if x not in have]
        if extra and index[k].get("basis") == e.get("basis"):
            have.extend(extra)
            grown += 1
    if fresh or grown:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    return fresh, grown


def edge_strength(g: Graph, e: Edge) -> float:
    s = REL_WEIGHT[e.rel] * BASIS_WEIGHT[e.basis] * e.confidence
    if e.basis == "observed":
        s *= max(g.source_weight[g.points[p].source] * g.points[p].confidence for p in e.evidence)
    return s


def _walk(g: Graph, seeds: dict[str, float], alpha: float, rounds: int) -> dict[str, float]:
    adj: dict[str, dict[str, float]] = defaultdict(dict)
    for e in g.edges:
        w = g.strength[e.key]
        if w <= 0:
            continue
        adj[e.src][e.dst] = adj[e.src].get(e.dst, 0.0) + w
        adj[e.dst][e.src] = adj[e.dst].get(e.src, 0.0) + w
    total = sum(seeds.values()) or 1.0
    restart = {k: v / total for k, v in seeds.items()}
    r = dict(restart)
    for _ in range(rounds):
        nxt: dict[str, float] = {k: alpha * v for k, v in restart.items()}
        for u, mass in r.items():
            out = adj.get(u)
            if not out:
                nxt[u] = nxt.get(u, 0.0) + (1 - alpha) * mass
                continue
            tot = sum(out.values())
            for v, w in sorted(out.items()):
                nxt[v] = nxt.get(v, 0.0) + (1 - alpha) * mass * w / tot
        r = nxt
    return r


def affinity(g: Graph, alpha: float = 0.3, rounds: int = 60) -> dict[str, float]:
    """Every node's affinity to Loz, 1.0 for the strongest. Loz herself is left out."""
    pos = _walk(g, {LOZ: 1.0}, alpha, rounds)
    dislikes = {e.dst: e.confidence for e in g.edges if e.src == LOZ and e.rel == "dislikes"}
    if dislikes:
        neg = _walk(g, dislikes, alpha, rounds)
        top = max(pos.get(k, 0.0) for k in dislikes) or max(pos.values())
        for k, v in neg.items():
            pos[k] = pos.get(k, 0.0) - 0.5 * v * top / max(neg.values())
        for k in dislikes:
            pos[k] = -abs(pos.get(k, 0.0)) - 1e-6
    pos.pop(LOZ, None)
    peak = max((v for v in pos.values() if v > 0), default=0.0)
    return {k: (v / peak if peak else 0.0) for k, v in pos.items()}


def direct(g: Graph, rels: Iterable[str] = ("likes", "values")) -> dict[str, Edge]:
    """What she likes or values directly: node -> the edge from her."""
    rels = set(rels)
    return {e.dst: e for e in g.edges if e.src == LOZ and e.rel in rels}


def themes(g: Graph, aff: dict[str, float]) -> list[tuple[str, list[str], float]]:
    """Attributes two or more of her likes share, strongest first: (node, the likes behind it, affinity)."""
    # A theme is carried by things she likes (a brand, a song, a material, a
    # style), never by another attribute: green and decor do not make coloured
    # glass a theme.
    liked = {n for n in direct(g, ("likes",)) if g.entities[n].type in THING_TYPES}
    out = []
    for nid, ent in g.entities.items():
        if ent.type not in ATTRIBUTE_TYPES or nid == LOZ:
            continue
        support = sorted({m for e, m in g.neighbours(nid) if m in liked and m != nid and e.rel not in ("needs",)})
        if nid in liked:
            support = [s for s in support if s != nid]
        if len(support) >= 2:
            out.append((nid, support, aff.get(nid, 0.0)))
    out.sort(key=lambda x: (-len(x[1]), -x[2], x[0]))
    return out


def explain(g: Graph, nid: str) -> str:
    """One line on why a node is near her: her own words if she likes it, else the link that brings it close."""
    for e in g.edges:
        if e.src == LOZ and e.dst == nid and e.rel != "needs":
            return _evidence_text(g, e)
    best: tuple[float, str] | None = None
    liked = direct(g)
    for e, m in g.neighbours(nid):
        if m in liked:
            s = g.strength[e.key]
            line = f"{g.label(nid)} {_rel_words(e, nid)} {g.label(m)}, and {_evidence_text(g, liked[m])}"
            if best is None or s > best[0]:
                best = (s, line)
    return best[1] if best else f"{g.label(nid)} is further out in the graph"


def _rel_words(e: Edge, nid: str) -> str:
    forward = {"is_a": "is a kind of", "has": "has", "from": "is from", "by": "is by", "similar_to": "is like",
               "part_of": "is part of", "relates_to": "goes with"}
    back = {"is_a": "includes", "has": "is a quality of", "from": "is where we find", "by": "made",
            "similar_to": "is like", "part_of": "includes", "relates_to": "goes with"}
    return (forward if e.src == nid else back).get(e.rel, "links to")


def _evidence_text(g: Graph, e: Edge) -> str:
    if e.basis == "observed":
        return " / ".join(g.points[p].text.rstrip(". ") for p in e.evidence)
    if e.basis == "confirmed":
        return f"Krish confirmed it ({e.evidence[0]})"
    if e.basis == "interpreted":
        return e.evidence[0]
    return f"{e.basis}: {e.evidence[0]}"
