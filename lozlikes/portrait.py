"""Her portrait: what the things she likes say about who she is.

data/portrait.jsonl holds one row per `portrait:` node:

    {"id": "portrait:considered-style", "statement": "...", "confidence": 0.75,
     "implies": ["one excellent classic from a maker she trusts"],
     "avoid": ["two of her likes glued into one object"],
     "added": "2026-12-21", "by": "claude"}

The graph holds its evidence: `signals` links from the things she likes, each
with its reasoning. A statement held up by fewer than two signals is a hunch:
it is shown as a question for Krish and carries no weight until confirmed.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from pathlib import Path

from .graph import Graph
from .points import PointError, parse_confidence, parse_date, read_jsonl

MIN_SIGNALS = 2


@dataclass(frozen=True)
class Trait:
    id: str
    statement: str
    confidence: float
    implies: tuple[str, ...]
    avoid: tuple[str, ...]
    added: dt.date
    by: str

    def signals(self, g: Graph) -> list[str]:
        return sorted(e.src for e in g.edges if e.rel == "signals" and e.dst == self.id)

    def hunch(self, g: Graph) -> bool:
        return len(self.signals(g)) < MIN_SIGNALS


def load(root: Path, g: Graph) -> list[Trait]:
    out: list[Trait] = []
    seen: set[str] = set()
    for n, raw in read_jsonl(root / "data" / "portrait.jsonl"):
        where = f"portrait.jsonl:{n}"
        pid = str(raw.get("id", ""))
        if pid not in g.entities or g.entities[pid].type != "portrait":
            raise PointError(f"{where}: {pid!r} is not a portrait: node in entities.jsonl")
        if pid in seen:
            raise PointError(f"{where}: {pid} appears twice")
        seen.add(pid)
        statement = str(raw.get("statement", "")).strip()
        if not statement:
            raise PointError(f"{where}: {pid}: statement is empty")
        lists = {}
        for key in ("implies", "avoid"):
            v = raw.get(key, [])
            if not isinstance(v, list) or not all(isinstance(x, str) and x.strip() for x in v):
                raise PointError(f"{where}: {pid}: {key} must be a list of sentences")
            lists[key] = tuple(x.strip() for x in v)
        if not lists["implies"]:
            raise PointError(f"{where}: {pid}: say what it implies for a gift")
        extra = set(raw) - {"id", "statement", "confidence", "implies", "avoid", "added", "by"}
        if extra:
            raise PointError(f"{where}: {pid}: unknown fields {sorted(extra)}")
        out.append(Trait(pid, statement, parse_confidence(raw.get("confidence"), where), lists["implies"],
                         lists["avoid"], parse_date(raw.get("added"), f"{where} added"),
                         str(raw.get("by", "")).strip() or "unknown"))
    missing = [nid for nid, e in g.entities.items() if e.type == "portrait" and nid not in seen]
    if missing:
        raise PointError(f"portrait.jsonl: no row for {missing}")
    return out
