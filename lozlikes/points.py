"""Observations: one thing learned about Loz, and where it was learned.

data/points.jsonl is the evidence layer under the graph. Each line is one
observation:

    {"id": "orb-2a88a046-6a9", "observed": "2026-12-05", "source": "orb",
     "kind": "like", "text": "She likes jewellery from Catbird.",
     "evidence": "Control Centre life_bank 2a88a046-...", "confidence": 1.0}

What an observation means lives in the graph (data/graph/), as edges whose
evidence names the observation's id. An observation never carries meaning of
its own beyond its sentence, so there is one place that says what she likes.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

KINDS = ("like", "interest", "dislike", "fact", "constraint")

ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,80}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class PointError(ValueError):
    """Data that does not meet the contract. The message names where."""


@dataclass(frozen=True)
class Point:
    id: str
    observed: dt.date
    source: str
    kind: str
    text: str
    evidence: str
    confidence: float = 1.0

    def to_json(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "id": self.id,
            "observed": self.observed.isoformat(),
            "source": self.source,
            "kind": self.kind,
            "text": self.text,
            "evidence": self.evidence,
        }
        if self.confidence != 1.0:
            out["confidence"] = self.confidence
        return out


def parse_date(value: Any, where: str) -> dt.date:
    text = str(value or "")
    if not DATE_RE.match(text):
        raise PointError(f"{where}: date {text!r} must be YYYY-MM-DD")
    try:
        return dt.date.fromisoformat(text)
    except ValueError as e:
        raise PointError(f"{where}: {text!r} is not a date") from e


def parse_confidence(value: Any, where: str) -> float:
    try:
        c = float(1.0 if value is None else value)
    except (TypeError, ValueError) as e:
        raise PointError(f"{where}: confidence must be a number") from e
    if not 0.0 < c <= 1.0:
        raise PointError(f"{where}: confidence must be above 0 and at most 1")
    return c


def parse(raw: dict[str, Any], sources: Iterable[str], where: str = "") -> Point:
    at = f"{where}: " if where else ""
    if not isinstance(raw, dict):
        raise PointError(f"{at}a point is a JSON object")
    pid = str(raw.get("id", ""))
    if not ID_RE.match(pid):
        raise PointError(f"{at}id {pid!r} must be lowercase letters, digits, dot, dash or underscore")
    day = parse_date(raw.get("observed"), f"{at}{pid} observed")
    source = str(raw.get("source", ""))
    if source not in set(sources):
        raise PointError(f"{at}{pid}: source {source!r} is not in config.json")
    kind = str(raw.get("kind", ""))
    if kind not in KINDS:
        raise PointError(f"{at}{pid}: kind {kind!r} must be one of {list(KINDS)}")
    text = str(raw.get("text", "")).strip()
    if not text:
        raise PointError(f"{at}{pid}: text is empty")
    evidence = str(raw.get("evidence", "")).strip()
    if not evidence:
        raise PointError(f"{at}{pid}: evidence is empty; say where this was learned")
    confidence = parse_confidence(raw.get("confidence"), f"{at}{pid}")
    unknown = set(raw) - {"id", "observed", "source", "kind", "text", "evidence", "confidence"}
    if unknown:
        raise PointError(f"{at}{pid}: unknown fields {sorted(unknown)}; meaning belongs in data/graph/")
    return Point(pid, day, source, kind, text, evidence, confidence)


def read_jsonl(path: Path) -> list[tuple[int, dict[str, Any]]]:
    rows: list[tuple[int, dict[str, Any]]] = []
    if not path.exists():
        return rows
    for n, line in enumerate(path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append((n, json.loads(line)))
        except json.JSONDecodeError as e:
            raise PointError(f"{path.name}:{n}: not JSON ({e.msg})") from e
    return rows


def load(path: Path, sources: Iterable[str]) -> list[Point]:
    """Every observation, validated. Fails on the first bad line or a repeated id."""
    sources = list(sources)
    points: list[Point] = []
    seen: set[str] = set()
    for n, raw in read_jsonl(path):
        point = parse(raw, sources, where=f"{path.name}:{n}")
        if point.id in seen:
            raise PointError(f"{path.name}:{n}: id {point.id} appears twice")
        seen.add(point.id)
        points.append(point)
    return points


def append_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def append(path: Path, new: Iterable[Point], existing: Iterable[Point]) -> list[Point]:
    """Append the points whose id is not already on file. Idempotent."""
    have = {p.id for p in existing}
    added = [p for p in new if p.id not in have]
    if added:
        append_jsonl(path, (p.to_json() for p in added))
    return added
