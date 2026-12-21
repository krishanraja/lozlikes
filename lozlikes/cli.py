"""lozlikes check | build | collect

check    validates every observation, node, link and idea; fails on the first problem.
build    rebuilds GRAPH.md, IDEAS.md and BRIEF.md (the one file any AI tool reads to suggest
         ideas), and records the graph's size in state/history.jsonl.
collect  runs every source switched on in config.json and appends what is new.

Output is counts only. Nothing about her is printed, because this runs in
GitHub Actions and a run log is kept longer and seen more widely than a file.
A source switched on with its credential missing is reported as NOT WIRED and,
with --strict, fails the run: silence must never look like success.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path
from typing import Any

from . import graph, ideate, points, portrait, render
from .sources import NotWired, ReadFailed
from .sources import lozatron

ROOT = Path(__file__).resolve().parent.parent
COLLECTORS = {"lozatron": lozatron.collect}


def _config(root: Path) -> dict[str, Any]:
    return json.loads((root / "config.json").read_text())


def _today() -> dt.date:
    forced = os.environ.get("LOZLIKES_TODAY", "")
    return dt.date.fromisoformat(forced) if forced else dt.date.today()


def _summary(line: str) -> None:
    print(line)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a") as f:
            f.write(line + "\n")


def load_all(root: Path) -> tuple[dict[str, Any], list[points.Point], graph.Graph, list[ideate.Idea]]:
    cfg = _config(root)
    pts = points.load(root / "data" / "points.jsonl", cfg["sources"])
    g = graph.load(root, pts, cfg)
    portrait.load(root, g)  # validated here; build reads it again
    load_sizes(root)
    ideas = ideate.load_ideas(root, g)
    load_occasion(root, ideas)
    return cfg, pts, g, ideas


def check(root: Path) -> int:
    _, pts, g, ideas = load_all(root)
    traits = portrait.load(root, g)
    print(f"ok: {len(pts)} observations, {len(g.entities)} nodes, {len(g.edges)} links, "
          f"{len(traits)} portrait statements, {len(ideas)} ideas")
    return 0


def load_sizes(root: Path) -> dict[str, Any] | None:
    """Her sizes, read from her labels. Optional; validated when present."""
    path = root / "data" / "sizes.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    for key in ("summary", "observed", "evidence", "items"):
        if not data.get(key):
            raise points.PointError(f"sizes.json: {key} is missing")
    for n, item in enumerate(data["items"]):
        if not all(str(item.get(k, "")).strip() for k in ("brand", "item", "size")):
            raise points.PointError(f"sizes.json: item {n} needs brand, item and size")
    return data


OCCASION_KEYS = {"name", "updated", "until", "evidence", "situation", "must", "decided", "shortlist",
                 "out_for_now", "shops", "ask"}


def load_occasion(root: Path, ideas: list[ideate.Idea]) -> dict[str, Any] | None:
    """The gift moment Krish is shopping for now. Optional; validated when present."""
    path = root / "data" / "occasion.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    extra = set(data) - OCCASION_KEYS
    if extra:
        raise points.PointError(f"occasion.json: unknown fields {sorted(extra)}")
    for key in ("name", "updated", "until", "evidence", "situation", "must", "ask"):
        if not data.get(key):
            raise points.PointError(f"occasion.json: {key} is missing")
    for key in ("updated", "until"):
        dt.date.fromisoformat(data[key])
    known = {i.id for i in ideas}
    for key, need in (("shortlist", "note"), ("out_for_now", "why")):
        for row in data.get(key, []):
            if row.get("idea") not in known:
                raise points.PointError(f"occasion.json: {key} names an unknown idea {row.get('idea')!r}")
            if not str(row.get(need, "")).strip():
                raise points.PointError(f"occasion.json: {key} {row['idea']} needs {need}")
    for n, shop in enumerate(data.get("shops", [])):
        if not all(str(shop.get(k, "")).strip() for k in ("name", "for", "checked")):
            raise points.PointError(f"occasion.json: shop {n} needs name, for and checked")
    return data


def _record_history(root: Path, today: dt.date, s: dict[str, Any]) -> list[dict[str, Any]]:
    path = root / "state" / "history.jsonl"
    rows = [r for _, r in points.read_jsonl(path)]
    row = {"date": today.isoformat(), "nodes": s["nodes"], "edges": s["edges"],
           "first_hand": s["first_hand"], "observations": s["observations"]}
    rows = [r for r in rows if r.get("date") != row["date"]] + [row]
    rows.sort(key=lambda r: r["date"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return rows


def build(root: Path) -> int:
    cfg, pts, g, ideas = load_all(root)
    traits = portrait.load(root, g)
    today = _today()
    aff = graph.affinity(g)
    picked, ruled_out = ideate.rank_ideas(ideas, g, aff, int(cfg.get("top_ideas", 12)), float(cfg.get("diversity", 0.5)))
    seeds = ideate.seeds(g, aff, ideas, traits)
    expand = ideate.expand_next(g, aff)
    qs = ideate.questions(g, aff, traits)
    history = _record_history(root, today, render.stats(g))
    (root / "GRAPH.md").write_text(render.graph_md(g, aff, traits, expand, qs, today, history))
    (root / "IDEAS.md").write_text(render.ideas_md(picked, ruled_out, seeds, g, aff, today))
    (root / "BRIEF.md").write_text(render.brief_md(g, aff, traits, picked, ruled_out, qs, today, ideas, load_sizes(root),
                                                        load_occasion(root, ideas), pts, cfg["sources"]))
    _summary(f"- built: {len(g.entities)} nodes, {len(g.edges)} links, {len(picked)} ideas ranked, "
             f"{len(ruled_out)} ruled out, {len(seeds)} seeds, {len(qs)} questions")
    return 0


def collect(root: Path, strict: bool) -> int:
    cfg, pts, g, _ = load_all(root)
    problems = 0
    for key, scfg in cfg["sources"].items():
        if not scfg.get("collect"):
            continue
        fn = COLLECTORS.get(key)
        if fn is None:
            _summary(f"- {key}: switched on but has no collector in this repository")
            problems += 1
            continue
        try:
            new_points, new_edges = fn(scfg)
        except NotWired as e:
            _summary(f"- {key}: NOT WIRED. {e}")
            problems += 1
            continue
        except ReadFailed as e:
            _summary(f"- {key}: READ FAILED. {e}. Nothing was added; this is unknown, not zero.")
            problems += 1
            continue
        added = points.append(root / "data" / "points.jsonl", new_points, pts)
        pts += added
        fresh, grown = graph.merge_edges(root / "data" / "graph" / "edges.jsonl", new_edges)
        _summary(f"- {key}: read {len(new_points)}, new observations {len(added)}, "
                 f"new links {fresh}, links with new evidence {grown}")
    # Whatever was added must still load.
    load_all(root)
    return 1 if (strict and problems) else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="lozlikes")
    ap.add_argument("command", choices=["check", "build", "collect"])
    ap.add_argument("--strict", action="store_true", help="collect: fail when a switched-on source is not wired or fails")
    ap.add_argument("--root", type=Path, default=ROOT)
    args = ap.parse_args(argv)
    try:
        if args.command == "collect":
            return collect(args.root, args.strict)
        if args.command == "build":
            return build(args.root)
        return check(args.root)
    except points.PointError as e:
        print(f"DATA ERROR: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
