"""Build a small graph in a temporary repository for a test."""
import json
from pathlib import Path

CONFIG = {"version": 1, "half_life_days": 540, "top_ideas": 12, "diversity": 0.5,
          "sources": {"orb": {"weight": 1.0}, "lozatron": {"weight": 0.2}}}


def repo(tmp: Path, points=(), entities=(), edges=(), ideas=()) -> Path:
    (tmp / "data" / "graph").mkdir(parents=True, exist_ok=True)
    (tmp / "config.json").write_text(json.dumps(CONFIG))
    ents = [{"id": "person:loz", "label": "Loz"}] + list(entities)
    portrait = [{"id": e["id"], "statement": e["id"], "confidence": 0.7, "implies": ["something"],
                 "added": "2026-12-01", "by": "test"} for e in ents if e["id"].startswith("portrait:")]
    for name, rows in [("data/points.jsonl", points), ("data/graph/entities.jsonl", ents),
                       ("data/graph/edges.jsonl", edges), ("data/ideas.jsonl", ideas), ("data/portrait.jsonl", portrait)]:
        (tmp / name).write_text("".join(json.dumps(r) + "\n" for r in rows))
    return tmp


def point(pid, source="orb", text=None, confidence=1.0):
    return {"id": pid, "observed": "2026-12-01", "source": source, "kind": "like",
            "text": text or pid, "evidence": "test", "confidence": confidence}


def edge(src, rel, dst, basis="observed", evidence=("p-one",), confidence=1.0, **kw):
    return {"src": src, "rel": rel, "dst": dst, "basis": basis, "evidence": list(evidence),
            "confidence": confidence, "added": "2026-12-01", **kw}


def ent(nid, label=None):
    return {"id": nid, "label": label or nid.split(":")[1]}


def idea(iid, links, band="small"):
    return {"id": iid, "idea": iid, "links": list(links), "band": band, "added": "2026-12-01", "by": "test"}
