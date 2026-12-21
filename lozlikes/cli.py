"""lozlikes collect | build | check

collect  runs every source switched on in config.json, appends new points.
build    rebuilds PROFILE.md and IDEAS.md from data/.
check    validates data/ and exits non-zero on the first problem.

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
from typing import Any, Callable

from . import model, points, render
from .sources import NotWired, ReadFailed
from .sources import lozatron

ROOT = Path(__file__).resolve().parent.parent
COLLECTORS: dict[str, Callable[[dict[str, Any]], list[points.Point]]] = {
    "lozatron": lozatron.collect,
}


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


def collect(root: Path, strict: bool) -> int:
    cfg = _config(root)
    path = root / "data" / "points.jsonl"
    existing = points.load(path, cfg["sources"])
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
            new = fn(scfg)
        except NotWired as e:
            _summary(f"- {key}: NOT WIRED. {e}")
            problems += 1
            continue
        except ReadFailed as e:
            _summary(f"- {key}: READ FAILED. {e}. Nothing was added; this is unknown, not zero.")
            problems += 1
            continue
        added = points.append(path, new, existing)
        existing += added
        _summary(f"- {key}: read {len(new)}, new {len(added)}")
    return 1 if (strict and problems) else 0


def build(root: Path) -> int:
    cfg = _config(root)
    today = _today()
    pts = points.load(root / "data" / "points.jsonl", cfg["sources"])
    cands = model.load_candidates(root / "data" / "candidates.json")
    prof = model.build_profile(pts, cfg, today)
    picked, filtered = model.rank(cands, prof, int(cfg.get("top_ideas", 12)), float(cfg.get("diversity", 0.5)))
    (root / "PROFILE.md").write_text(render.profile_md(prof, cfg, today))
    (root / "IDEAS.md").write_text(render.ideas_md(picked, filtered, prof, today))
    _summary(f"- built: {len(pts)} points, {len(prof.weights)} facets, {len(picked)} ideas, {len(filtered)} ruled out")
    return 0


def check(root: Path) -> int:
    cfg = _config(root)
    pts = points.load(root / "data" / "points.jsonl", cfg["sources"])
    cands = model.load_candidates(root / "data" / "candidates.json")
    print(f"ok: {len(pts)} points, {len(cands)} candidates")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="lozlikes")
    ap.add_argument("command", choices=["collect", "build", "check"])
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
