import datetime as dt
import io
import json
import urllib.error

import pytest

from lozlikes import cli, points
from lozlikes.sources import NotWired, ReadFailed, lozatron


ROWS = [
    {"action": "more", "story_title": "Creator studio raises a round", "cluster_key": "a", "created_at": "2026-12-02T14:00:00+00:00"},
    {"action": "less", "story_title": "Platform tweaks an algorithm", "cluster_key": "b", "created_at": "2026-12-02T14:01:00+00:00"},
    {"action": "keep", "story_title": "Agency buys agency", "cluster_key": "c", "created_at": "2026-12-03T09:00:00+00:00"},
    {"action": "more", "story_title": "Build session test", "cluster_key": "d", "created_at": "2026-10-06T17:00:00+00:00"},
]


def test_taps_become_low_weight_evidence_and_not_for_me_is_left_out():
    pts = lozatron.to_points(ROWS, dt.date(2026, 10, 7))
    assert [p.confidence for p in pts] == [0.8, 0.5]
    assert all(p.source == "lozatron" for p in pts)
    edges = lozatron.to_edges(pts)
    assert {e["dst"] for e in edges} == {"interest:creator-economy", "interest:media-business"}
    assert all(e["evidence"] == [p.id for p in pts] and e["rel"] == "works_in" for e in edges)


def test_build_session_taps_are_ignored():
    pts = lozatron.to_points(ROWS, dt.date(2026, 10, 7))
    assert not any("Build session" in p.text for p in pts)


def test_the_same_tap_gets_the_same_id():
    a = lozatron.to_points(ROWS, None)
    b = lozatron.to_points(list(reversed(ROWS)), None)
    assert sorted(p.id for p in a) == sorted(p.id for p in b)


def test_a_missing_token_is_not_wired(monkeypatch):
    monkeypatch.delenv("LOZ_SIGNAL_READ_KEY", raising=False)
    with pytest.raises(NotWired):
        lozatron.collect({"supabase_url": "https://example.supabase.co"})


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_a_200_with_html_is_a_failed_read(monkeypatch):
    monkeypatch.setattr(lozatron.urllib.request, "urlopen", lambda *a, **k: _Resp(b"<html>oops</html>"))
    with pytest.raises(ReadFailed, match="JSON"):
        lozatron.fetch("https://x.supabase.co", "t")


def test_an_http_error_is_a_failed_read(monkeypatch):
    def boom(*a, **k):
        raise urllib.error.HTTPError("u", 401, "no", {}, None)
    monkeypatch.setattr(lozatron.urllib.request, "urlopen", boom)
    with pytest.raises(ReadFailed, match="401"):
        lozatron.fetch("https://x.supabase.co", "t")


def _repo(tmp_path, collect=True):
    import shutil
    from .conftest import ROOT
    shutil.copytree(ROOT / "data", tmp_path / "data")
    cfg = json.loads((ROOT / "config.json").read_text())
    cfg["sources"]["lozatron"]["collect"] = collect
    (tmp_path / "config.json").write_text(json.dumps(cfg))
    return tmp_path


def test_strict_collect_fails_loudly_when_a_switched_on_source_is_not_wired(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("LOZ_SIGNAL_READ_KEY", raising=False)
    root = _repo(tmp_path)
    assert cli.main(["collect", "--strict", "--root", str(root)]) == 1
    assert "NOT WIRED" in capsys.readouterr().out
    assert cli.main(["collect", "--root", str(root)]) == 0


def test_collect_appends_once_and_prints_counts_not_words(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("LOZ_SIGNAL_READ_KEY", "t")
    monkeypatch.setattr(lozatron, "fetch", lambda *a, **k: ROWS)
    root = _repo(tmp_path)
    before = (root / "data" / "points.jsonl").read_text().count("\n")
    assert cli.main(["collect", "--strict", "--root", str(root)]) == 0
    assert cli.main(["collect", "--strict", "--root", str(root)]) == 0
    after = (root / "data" / "points.jsonl").read_text().count("\n")
    assert after == before + 2
    out = capsys.readouterr().out
    assert "Creator studio" not in out
    assert "new observations 2" in out and "links with new evidence 2" in out
    assert "new observations 0" in out and "links with new evidence 0" in out


def test_build_writes_the_graph_the_ideas_and_the_history(tmp_path, monkeypatch):
    monkeypatch.setenv("LOZLIKES_TODAY", "2026-12-21")
    root = _repo(tmp_path)
    assert cli.main(["build", "--root", str(root)]) == 0
    assert cli.main(["build", "--root", str(root)]) == 0
    ideas = (root / "IDEAS.md").read_text()
    assert ideas.startswith("<!-- Generated") and "## 1." in ideas and "## What to explore next" in ideas
    assert "Serves: " in ideas and "rejected by Krish" in ideas
    g = (root / "GRAPH.md").read_text()
    assert "```mermaid" in g and "## Questions only Krish can answer" in g and "## Who she is" in g
    brief = (root / "BRIEF.md").read_text()
    for section in ("## Who she is", "## What she loves, as named", "## Rules every idea must pass",
                    "## The current best ideas", "## How to answer"):
        assert section in brief
    assert "Already rejected" in brief and "never search the web for her" in brief
    assert "## Her sizes" in brief and "UK 8" in brief
    assert "\u2014" not in brief and "\u2013" not in brief
    history = (root / "state" / "history.jsonl").read_text().splitlines()
    assert len(history) == 1, "one row a day, however often it builds"


def test_sizes_need_brand_item_and_size(tmp_path):
    import pytest
    from lozlikes.points import PointError
    root = _repo(tmp_path)
    bad = {"summary": "x", "observed": "2026-12-21", "evidence": "photos", "items": [{"brand": "A", "item": ""}]}
    (root / "data" / "sizes.json").write_text(json.dumps(bad))
    with pytest.raises(PointError, match="brand, item and size"):
        cli.load_sizes(root)
