"""Data points: one thing known about what Loz likes, and where it came from.

The file data/points.jsonl is the one source of truth. Each line is one point:

    {"id": "...", "observed": "YYYY-MM-DD", "source": "orb", "kind": "like",
     "text": "...", "facets": ["food", "gluten_free"], "evidence": "...",
     "confidence": 0.9}

Facets come from FACETS below, so a typo fails a test instead of quietly
becoming a facet nothing else carries. Add a facet here when a new kind of
like needs one; never invent one inside a point.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

# How each kind pulls on a facet. A fact is context (she lives in New York),
# so it nudges gently. A constraint never scores: it filters (see Rule).
KIND_SIGN: dict[str, float] = {
    "like": 1.0,
    "interest": 0.6,
    "fact": 0.3,
    "dislike": -1.0,
    "constraint": 0.0,
}

FACETS: dict[str, str] = {
    # What a gift is
    "food": "Food",
    "drink": "Drink",
    "beauty": "Beauty and skincare",
    "fashion": "Clothes and accessories",
    "jewellery": "Jewellery",
    "home": "Home",
    "decor": "Decor and styling",
    "stationery": "Paper, notebooks, planning",
    "books": "Books",
    "experience": "An experience rather than a thing",
    "travel": "Travel and trips",
    "wellness": "Rest and wellness",
    "class": "A class or something to learn by doing",
    "subscription": "Something that arrives regularly",
    "keepsake": "A keepsake that holds a memory",
    "music": "Music and records",
    # Who she is and what she cares about
    "gluten_free": "Gluten free",
    "australia": "Australia, home",
    "new_york": "New York",
    "playful": "Playful, interactive",
    "hands_on": "Making things with her hands",
    "detail": "Thoughtful detail, the things most people never see",
    "cared_for": "Being seen and cared for",
    "hosting": "Hosting and bringing people together",
    "design": "Design-led, aesthetics",
    "together": "Something they do together",
    "events": "Events and live experiences",
    "hospitality": "Hospitality and guest experience",
    "creator_economy": "The creator economy",
    "media_business": "How media businesses work",
    "beauty_industry": "The beauty industry",
    "storytelling": "Brands and stories",
    "directness": "No fluff, gets to the point",
    "ambition": "Drive, action, getting it done",
}

ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,80}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class PointError(ValueError):
    """A point that does not meet the contract. The message names the line."""


@dataclass(frozen=True)
class Rule:
    """A constraint's rule: if a gift carries `when`, it must also carry `then`.

    `when` empty means always. `exclude` lists facets a gift may not carry.
    """

    when: str = ""
    then: str = ""
    exclude: tuple[str, ...] = ()

    def blocks(self, facets: Iterable[str]) -> bool:
        have = set(facets)
        if any(f in have for f in self.exclude):
            return True
        if self.then and (not self.when or self.when in have):
            return self.then not in have
        return False


@dataclass(frozen=True)
class Point:
    id: str
    observed: dt.date
    source: str
    kind: str
    text: str
    facets: tuple[str, ...]
    evidence: str
    confidence: float = 1.0
    rule: Rule | None = None
    extra: dict[str, Any] = field(default_factory=dict, compare=False, hash=False)

    def to_json(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "id": self.id,
            "observed": self.observed.isoformat(),
            "source": self.source,
            "kind": self.kind,
            "text": self.text,
            "facets": list(self.facets),
            "evidence": self.evidence,
        }
        if self.confidence != 1.0:
            out["confidence"] = self.confidence
        if self.rule:
            rule: dict[str, Any] = {}
            if self.rule.when:
                rule["when"] = self.rule.when
            if self.rule.then:
                rule["then"] = self.rule.then
            if self.rule.exclude:
                rule["exclude"] = list(self.rule.exclude)
            out["rule"] = rule
        out.update(self.extra)
        return out


def parse(raw: dict[str, Any], sources: Iterable[str], where: str = "") -> Point:
    """One point from its JSON, or PointError saying exactly what is wrong."""
    at = f"{where}: " if where else ""
    if not isinstance(raw, dict):
        raise PointError(f"{at}a point is a JSON object")
    pid = str(raw.get("id", ""))
    if not ID_RE.match(pid):
        raise PointError(f"{at}id {pid!r} must be lowercase letters, digits, dot, dash or underscore")
    observed = str(raw.get("observed", ""))
    if not DATE_RE.match(observed):
        raise PointError(f"{at}{pid}: observed must be YYYY-MM-DD")
    try:
        day = dt.date.fromisoformat(observed)
    except ValueError as e:
        raise PointError(f"{at}{pid}: observed {observed!r} is not a date") from e
    source = str(raw.get("source", ""))
    if source not in set(sources):
        raise PointError(f"{at}{pid}: source {source!r} is not in config.json")
    kind = str(raw.get("kind", ""))
    if kind not in KIND_SIGN:
        raise PointError(f"{at}{pid}: kind {kind!r} must be one of {sorted(KIND_SIGN)}")
    text = str(raw.get("text", "")).strip()
    if not text:
        raise PointError(f"{at}{pid}: text is empty")
    facets = raw.get("facets", [])
    if not isinstance(facets, list) or not all(isinstance(f, str) for f in facets):
        raise PointError(f"{at}{pid}: facets must be a list of names")
    unknown = [f for f in facets if f not in FACETS]
    if unknown:
        raise PointError(f"{at}{pid}: unknown facets {unknown}; add them to FACETS first")
    evidence = str(raw.get("evidence", "")).strip()
    if not evidence:
        raise PointError(f"{at}{pid}: evidence is empty; say where this was learned")
    try:
        confidence = float(raw.get("confidence", 1.0))
    except (TypeError, ValueError) as e:
        raise PointError(f"{at}{pid}: confidence must be a number") from e
    if not 0.0 < confidence <= 1.0:
        raise PointError(f"{at}{pid}: confidence must be above 0 and at most 1")
    rule = None
    if kind == "constraint":
        r = raw.get("rule")
        if not isinstance(r, dict):
            raise PointError(f"{at}{pid}: a constraint needs a rule")
        exclude = tuple(r.get("exclude", []) or [])
        named = [x for x in (r.get("when", ""), r.get("then", ""), *exclude) if x]
        bad = [x for x in named if x not in FACETS]
        if bad:
            raise PointError(f"{at}{pid}: rule names unknown facets {bad}")
        if not (r.get("then") or exclude):
            raise PointError(f"{at}{pid}: a rule needs then or exclude")
        rule = Rule(when=str(r.get("when", "")), then=str(r.get("then", "")), exclude=exclude)
    known = {"id", "observed", "source", "kind", "text", "facets", "evidence", "confidence", "rule"}
    extra = {k: v for k, v in raw.items() if k not in known}
    return Point(pid, day, source, kind, text, tuple(facets), evidence, confidence, rule, extra)


def load(path: Path, sources: Iterable[str]) -> list[Point]:
    """Every point in the file, validated. Fails on the first bad line or a repeated id."""
    sources = list(sources)
    points: list[Point] = []
    seen: set[str] = set()
    if not path.exists():
        return points
    for n, line in enumerate(path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError as e:
            raise PointError(f"{path.name}:{n}: not JSON ({e.msg})") from e
        point = parse(raw, sources, where=f"{path.name}:{n}")
        if point.id in seen:
            raise PointError(f"{path.name}:{n}: id {point.id} appears twice")
        seen.add(point.id)
        points.append(point)
    return points


def append(path: Path, new: Iterable[Point], existing: Iterable[Point]) -> list[Point]:
    """Append the points whose id is not already on file. Returns what was added.

    Idempotent: collecting the same signal twice adds it once.
    """
    have = {p.id for p in existing}
    added = [p for p in new if p.id not in have]
    if added:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as f:
            for p in added:
                f.write(json.dumps(p.to_json(), ensure_ascii=False) + "\n")
    return added
