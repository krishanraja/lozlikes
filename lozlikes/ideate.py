"""Ideation: what to give her, grounded in who she is.

Every idea serves her portrait (data/portrait.jsonl): it links at least one
`portrait:` node, and says in `why` what it answers in her. Then a critic
rules ideas out, each with its reason:

  rejected    Krish turned it down (kept on file so it is never proposed again)
  a rule      food must be gluten free
  a dislike   it uses something she does not like
  context     it uses a like outside where that like holds (green is what she
              likes in coloured glass, not in jewellery)
  mash-up     it glues two of her likes from different parts of her life into
              one object (a green Catbird piece). One idea, one reason. An
              experience may bring several together; an object may not.

What is left is ranked by how close its nodes sit to her in the graph.

Seeds are directions no idea serves yet: what each part of her portrait
implies, and researched lookalikes of what she loves. Ideas are written only
when Krish asks (docs/ideate.md); the weekly run only adds what is new.
"""
from __future__ import annotations

import datetime as dt
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .graph import GIFTABLE_TYPES, LOZ, Graph, direct
from .points import PointError, parse_date, read_jsonl
from .portrait import Trait

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")
BANDS = ("small", "medium", "big")
EXPERIENCE = "category:experience"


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
    why: str = ""
    rejected_by: str = ""
    rejected_reason: str = ""

    def serves(self, g: Graph) -> list[str]:
        return [n for n in self.links if g.entities[n].type == "portrait"]


def load_ideas(root: Path, g: Graph) -> list[Idea]:
    has_portrait = any(e.type == "portrait" for e in g.entities.values())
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
        rejected: dict[str, Any] = raw.get("rejected") or {}
        if rejected and not (isinstance(rejected, dict) and rejected.get("by") and rejected.get("reason")):
            raise PointError(f"{where}: {iid}: rejected needs by and reason")
        serves = [x for x in links if g.entities[x].type == "portrait"]
        if has_portrait and not rejected and not serves:
            raise PointError(f"{where}: {iid}: an idea must serve her portrait (link a portrait: node) or be rejected")
        extra = set(raw) - {"id", "idea", "links", "band", "added", "by", "note", "url", "why", "rejected"}
        if extra:
            raise PointError(f"{where}: {iid}: unknown fields {sorted(extra)}")
        out.append(Idea(iid, text, tuple(dict.fromkeys(links)), band,
                        parse_date(raw.get("added"), f"{where} {iid} added"),
                        str(raw.get("by", "")).strip() or "unknown", str(raw.get("note", "")).strip(), url,
                        str(raw.get("why", "")).strip(), str(rejected.get("by", "")),
                        str(rejected.get("reason", ""))))
    return out


def rules(g: Graph) -> list[tuple[str, str, str]]:
    """(category, what it needs, why) for every `needs` edge from her."""
    out = []
    for e in g.edges:
        if e.src == LOZ and e.rel == "needs":
            why = g.points[e.evidence[0]].text if e.basis == "observed" else e.evidence[0]
            out.append((e.scope, e.dst, why))
    return out


def _category_of(g: Graph, nid: str) -> str:
    for e in g.edges:
        if e.src == nid and e.rel in ("is_a", "relates_to") and g.entities[e.dst].type == "category":
            return e.dst
    return nid


def blocked(idea: Idea, g: Graph) -> list[str]:
    if idea.rejected_by:
        return [f"rejected by {idea.rejected_by}: {idea.rejected_reason}"]
    reasons = []
    links = set(idea.links)
    for scope, need, why in rules(g):
        if scope in links and need not in links:
            reasons.append(why)
    for e in g.edges:
        if e.src != LOZ or e.dst not in links:
            continue
        if e.rel == "dislikes":
            reasons.append(f"she does not like {g.label(e.dst)}")
        elif e.rel == "likes" and e.context and e.context not in links:
            reasons.append(f"out of context: she likes {g.label(e.dst)} in {g.label(e.context)}, "
                           f"and nothing says it carries further")
    if EXPERIENCE not in links:
        liked = direct(g, ("likes",))
        cats: dict[str, str] = {}
        for n in idea.links:
            if n in liked and g.entities[n].type in GIFTABLE_TYPES:
                cats.setdefault(_category_of(g, n), n)
        if len(cats) >= 2:
            a, b = list(cats.values())[:2]
            reasons.append(f"mash-up: it glues {g.label(a)} and {g.label(b)} into one thing. One idea, one reason")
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
    kind: str  # serve | lookalike
    text: str
    nodes: tuple[str, ...]
    score: float


def seeds(g: Graph, aff: dict[str, float], ideas: list[Idea], traits: list[Trait], limit: int = 10) -> list[Seed]:
    active = [i for i in ideas if not blocked(i, g)]
    out: list[Seed] = []

    # Serve: what each part of who she is implies, weighted to the parts fewest ideas serve.
    served: dict[str, int] = {}
    for i in active:
        for p in i.serves(g):
            served[p] = served.get(p, 0) + 1
    for t in traits:
        if t.hunch(g):
            continue
        gap = 1.0 / (1 + served.get(t.id, 0))
        for line in t.implies:
            out.append(Seed("serve", f"{g.label(t.id)}: {line}", (t.id,), t.confidence * gap * (1 + aff.get(t.id, 0))))

    # Lookalikes: researched as similar to something she loves, and not yet in an idea.
    liked = direct(g, ("likes",))
    in_ideas = {n for i in ideas for n in i.links}
    for nid, ent in g.entities.items():
        if ent.type not in GIFTABLE_TYPES or nid in liked or nid in in_ideas:
            continue
        similar = sorted({m for e, m in g.neighbours(nid) if m in liked and e.rel == "similar_to"})
        if similar:
            out.append(Seed("lookalike", f"{ent.label}: like {', '.join(g.label(v) for v in similar)}",
                            (nid, *similar), aff.get(nid, 0.0)))

    out.sort(key=lambda s: (-s.score, s.kind, s.text))
    per_node: dict[str, int] = {}
    picked = []
    for s in out:
        if per_node.get(s.nodes[0], 0) >= 2:
            continue
        picked.append(s)
        per_node[s.nodes[0]] = per_node.get(s.nodes[0], 0) + 1
        if len(picked) >= limit:
            break
    return picked


def expand_next(g: Graph, aff: dict[str, float], limit: int = 5) -> list[tuple[str, int, float]]:
    """High-affinity giftable things with the fewest known links, for an on-demand research pass."""
    out = []
    for nid, ent in g.entities.items():
        if ent.type not in GIFTABLE_TYPES or aff.get(nid, 0) <= 0:
            continue
        known = sum(1 for e, _ in g.neighbours(nid) if not (e.src == LOZ and e.dst == nid))
        out.append((nid, known, aff[nid] / (1 + known)))
    out.sort(key=lambda x: (-x[2], x[0]))
    return out[:limit]


def questions(g: Graph, aff: dict[str, float], traits: list[Trait], limit: int = 6) -> list[str]:
    """What only Krish can answer, strongest first."""
    out: list[tuple[float, str]] = []
    for t in traits:
        if t.hunch(g) or t.confidence < 0.6:
            out.append((1.0 + t.confidence, f"Is this her? {t.statement}"))
    for e in g.edges:
        if e.src != LOZ or e.rel in ("needs", "signals"):
            continue
        shaky = e.basis == "inferred" or e.confidence < 0.8
        if shaky and aff.get(e.dst, 0) > 0.05:
            out.append((aff[e.dst], f"Is this right: {g.label(e.dst)}? It rests on {e.basis} evidence at confidence {e.confidence:.1f}."))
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
