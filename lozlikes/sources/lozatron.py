"""Lozatron: Lauren's work news brief. Her taps on it are low-weight clues.

What it reads: public.loz_recent_signals, a SECURITY DEFINER function that
returns action, story_title, cluster_key and created_at, never her notes.
It is called with the scoped reader token (role lozatron_reader, which can run
that one function and read no table), the same credential Lozatron's own
learning loop uses. Never the service key.

How a tap becomes knowledge. "More like this", "keep" and "ask" say she cares
about the business story, so each becomes an observation, and its id is added
as evidence to her `works_in` links to the creator economy and media business,
at Lozatron's low source weight. "Not for me" is a verdict
on one news story, not on a kind of gift, so it is left out rather than pushed
against a facet. Taps before `ignore_before` in config.json are left out: every
tap on 6 October 2026 came from the build session's tests.

Nothing read here is printed: the workflow log shows counts only.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import urllib.error
import urllib.request
from typing import Any

from ..points import Point
from . import NotWired, ReadFailed

CONFIDENCE = {"more": 0.8, "ask": 0.6, "keep": 0.5}
INTERESTS = ("interest:creator-economy", "interest:media-business")
VERB = {"more": "More like this", "ask": "Chase this", "keep": "Keep"}


def fetch(base_url: str, token: str, days: int = 180, timeout: float = 20.0) -> list[dict[str, Any]]:
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/rest/v1/rpc/loz_recent_signals",
        data=json.dumps({"p_days": int(days)}).encode(),
        method="POST",
        headers={
            "apikey": token,
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        raise ReadFailed(f"loz_recent_signals answered HTTP {e.code}") from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise ReadFailed(f"loz_recent_signals unreachable ({type(e).__name__})") from e
    try:
        rows = json.loads(body)
    except json.JSONDecodeError as e:
        # Trust the body, not the status: a 200 with an HTML page is a failure.
        raise ReadFailed("loz_recent_signals did not return JSON") from e
    if not isinstance(rows, list):
        raise ReadFailed("loz_recent_signals did not return a list")
    return rows


def to_points(rows: list[dict[str, Any]], ignore_before: dt.date | None) -> list[Point]:
    out: list[Point] = []
    for r in rows:
        action = str(r.get("action", ""))
        title = " ".join(str(r.get("story_title", "")).split())
        when = str(r.get("created_at", ""))
        if action not in CONFIDENCE or not title or len(when) < 10:
            continue
        try:
            day = dt.date.fromisoformat(when[:10])
        except ValueError:
            continue
        if ignore_before and day < ignore_before:
            continue
        digest = hashlib.sha256(f"{when}|{action}|{title}".encode()).hexdigest()[:12]
        out.append(Point(
            id=f"lozatron-{digest}",
            observed=day,
            source="lozatron",
            kind="like",
            text=f"{VERB[action]} on the Lozatron story: {title[:200]}",
            evidence="lozatron.signals via public.loz_recent_signals",
            confidence=CONFIDENCE[action],
        ))
    return out


def to_edges(pts: list[Point]) -> list[dict[str, Any]]:
    """Her work-interest links, carrying the taps as evidence. Merged into existing links by key."""
    if not pts:
        return []
    added = max(p.observed for p in pts).isoformat()
    return [{"src": "person:loz", "rel": "works_in", "dst": dst, "basis": "observed",
             "evidence": [p.id for p in pts], "confidence": 1.0, "added": added} for dst in INTERESTS]


def collect(cfg: dict[str, Any]) -> tuple[list[Point], list[dict[str, Any]]]:
    token = os.environ.get("LOZ_SIGNAL_READ_KEY", "").strip()
    base = (os.environ.get("SUPABASE_URL", "") or cfg.get("supabase_url", "")).strip()
    if not token or not base:
        raise NotWired("LOZ_SIGNAL_READ_KEY is not set (the scoped reader token Lozatron's learn.yml uses)")
    ignore = cfg.get("ignore_before")
    ignore_before = dt.date.fromisoformat(ignore) if ignore else None
    pts = to_points(fetch(base, token), ignore_before)
    return pts, to_edges(pts)
