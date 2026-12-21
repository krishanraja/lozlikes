"""The lookalike model: what she likes, as facet weights, and gifts ranked against it.

HOW IT WORKS, IN ONE PARAGRAPH

Every data point pulls on its facets: how hard depends on its kind (a like
pulls more than a fact, a dislike pushes), its source (Krish's own notes count
five times a Lozatron tap), its confidence, and its age (a like from two years
ago counts half). Summed, that is her profile. A gift idea carries facets too,
so its score is how much of her profile it shares, divided by the square root
of how many facets it claims, so a gift that is vaguely about everything does
not beat one that is exactly her. Constraints (gluten free) filter before
anything is scored. The top ideas are picked one at a time, and a facet that
has already been used counts half as much each time it comes up again, so the
list is not twelve versions of the same dinner.

Deterministic and explainable on purpose: every score lists the points behind
it, so "why is this here" is answered by reading IDEAS.md.
"""
from __future__ import annotations

import datetime as dt
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .points import FACETS, KIND_SIGN, Point, PointError, Rule

DECAYING = {"like", "interest", "dislike"}


@dataclass
class Profile:
    weights: dict[str, float] = field(default_factory=dict)
    # facet -> [(point id, contribution)], strongest first
    behind: dict[str, list[tuple[str, float]]] = field(default_factory=dict)
    rules: list[tuple[str, Rule]] = field(default_factory=list)
    by_source: dict[str, int] = field(default_factory=dict)
    points: dict[str, Point] = field(default_factory=dict)


def age_factor(observed: dt.date, today: dt.date, half_life_days: float) -> float:
    days = max(0, (today - observed).days)
    return 0.5 ** (days / half_life_days) if half_life_days > 0 else 1.0


def build_profile(points: list[Point], config: dict[str, Any], today: dt.date) -> Profile:
    sources = config["sources"]
    half_life = float(config.get("half_life_days", 540))
    profile = Profile()
    for p in points:
        profile.points[p.id] = p
        profile.by_source[p.source] = profile.by_source.get(p.source, 0) + 1
        if p.rule:
            profile.rules.append((p.id, p.rule))
        sign = KIND_SIGN[p.kind]
        if not sign or not p.facets:
            continue
        pull = sign * float(sources[p.source]["weight"]) * p.confidence
        if p.kind in DECAYING:
            pull *= age_factor(p.observed, today, half_life)
        for facet in p.facets:
            profile.weights[facet] = profile.weights.get(facet, 0.0) + pull
            profile.behind.setdefault(facet, []).append((p.id, pull))
    for facet in profile.behind:
        profile.behind[facet].sort(key=lambda x: -abs(x[1]))
    return profile


@dataclass(frozen=True)
class Candidate:
    id: str
    idea: str
    facets: tuple[str, ...]
    band: str
    note: str = ""


BANDS = ("small", "medium", "big")


def load_candidates(path: Path) -> list[Candidate]:
    raw = json.loads(path.read_text())
    out: list[Candidate] = []
    seen: set[str] = set()
    for i, c in enumerate(raw.get("candidates", [])):
        cid = str(c.get("id", ""))
        if not cid or cid in seen:
            raise PointError(f"candidates.json #{i}: id {cid!r} is empty or repeated")
        seen.add(cid)
        facets = tuple(c.get("facets", []))
        bad = [f for f in facets if f not in FACETS]
        if bad:
            raise PointError(f"candidates.json {cid}: unknown facets {bad}")
        band = str(c.get("band", ""))
        if band not in BANDS:
            raise PointError(f"candidates.json {cid}: band must be one of {BANDS}")
        if not str(c.get("idea", "")).strip():
            raise PointError(f"candidates.json {cid}: idea is empty")
        out.append(Candidate(cid, str(c["idea"]).strip(), facets, band, str(c.get("note", "")).strip()))
    return out


@dataclass
class Ranked:
    candidate: Candidate
    score: float
    drivers: list[tuple[str, float]]  # facet, its share of the score


def blocked_by(candidate: Candidate, profile: Profile) -> list[str]:
    """The ids of the constraints that rule this gift out."""
    return [pid for pid, rule in profile.rules if rule.blocks(candidate.facets)]


def _score(candidate: Candidate, weights: dict[str, float], used: dict[str, int], diversity: float) -> tuple[float, list[tuple[str, float]]]:
    if not candidate.facets:
        return 0.0, []
    parts: list[tuple[str, float]] = []
    for facet in candidate.facets:
        w = weights.get(facet, 0.0)
        if w > 0:
            w *= (1.0 - diversity) ** used.get(facet, 0)
        parts.append((facet, w))
    norm = math.sqrt(len(candidate.facets))
    total = sum(w for _, w in parts) / norm
    drivers = sorted(((f, w / norm) for f, w in parts if w), key=lambda x: -x[1])
    return total, drivers


def rank(candidates: list[Candidate], profile: Profile, top: int, diversity: float) -> tuple[list[Ranked], list[tuple[Candidate, list[str]]]]:
    """The top ideas, picked greedily with diminishing returns per facet, and what was filtered out."""
    allowed: list[Candidate] = []
    filtered: list[tuple[Candidate, list[str]]] = []
    for c in candidates:
        why = blocked_by(c, profile)
        (filtered.append((c, why)) if why else allowed.append(c))
    picked: list[Ranked] = []
    used: dict[str, int] = {}
    pool = list(allowed)
    while pool and len(picked) < top:
        scored = [(c, *_score(c, profile.weights, used, diversity)) for c in pool]
        # Ties break on id, so the list is the same every run.
        c, s, drivers = max(scored, key=lambda x: (round(x[1], 9), _neg_id(x[0].id)))
        if s <= 0:
            break
        picked.append(Ranked(c, s, drivers))
        for facet in c.facets:
            used[facet] = used.get(facet, 0) + 1
        pool.remove(c)
    return picked, filtered


def _neg_id(cid: str) -> tuple[int, ...]:
    return tuple(-ord(ch) for ch in cid)
