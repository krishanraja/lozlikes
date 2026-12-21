# The weekly run: additions only

Every Monday at 06:47 UTC a scheduled task wakes the Claude Code session
"lozlikes: weekly feed", which has this repository and the Control Center
connector. It only adds what Krish told the orb since last week. It does no
web research and writes no ideas: those run only when he asks
(docs/ideate.md), so the weekly run costs very little of his Claude usage.

It runs unattended: Krish allowed it to read his idea bank without asking
(21 Dec 2026), so `.claude/settings.json` allows `read_life_bank` and the git
and Python commands this run uses, and nothing else. If a Monday run still
stops for approval, switch the session "lozlikes: weekly feed" to Auto in its
mode menu.

The rules in AGENTS.md hold throughout: private, nothing reported to Control
Centre's activity log, never Krish's exact words, nothing printed about her,
nothing bought, booked or sent.

1. Pull `claude/intelligent-carson-ecfyhh`.
2. Call `read_life_bank` with tag `loz_likes`, then `together` (limit 100
   each). If the tool is missing or a read fails, change nothing and stop with
   one line saying so.
3. If every item's observation id (`orb-<first 12 characters of the item
   id>`, or `together-<same>`) is already in `data/points.jsonl`, stop at
   once: one line, "nothing new". No build, no commit.
4. For each new item (a together item only when it says what she likes,
   enjoys, dislikes or needs):
   - the observation: a short paraphrase, `evidence` "Control Centre
     life_bank <item id>", `observed` the item's date;
   - the nodes it names (`<type>:<slug>`, types in `lozlikes/graph.py`),
     reusing nodes that exist;
   - the links: `person:loz likes <node>` (or `dislikes`, `values`, or `needs`
     with a `scope`), basis `observed`, evidence the observation id; add
     `context` when the like holds only somewhere (green in glass); and the
     structure the note itself states (`is_a`, `from`, `has`, `by`), also
     observed. Nothing the note does not say.
   - A reaction to a gift ("she loved it", "not for her") is a `likes` or
     `dislikes` link on that gift's node.
5. `python3 -m pytest -q`, `python3 -m lozlikes check`, `python3 -m lozlikes
   build`. Commit "data: new notes from the orb" and push. End with one line
   of counts only.

The portrait is not revised here: reading what new likes say about her is
part of the on-demand idea run.
