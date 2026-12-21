# The weekly run: how the graph of Loz grows

Every Monday at 06:47 UTC the scheduled task "lozlikes: weekly Loz likes feed"
wakes the Claude Code session "lozlikes: Loz likes feed", which has this
repository and the Control Center connector. It does these four steps, in
order. Each one makes the graph stronger; together they are why next week's
ideas beat this week's.

The rules in AGENTS.md hold throughout: private, nothing reported to Control
Centre's activity log, never Krish's exact words, nothing printed about her,
nothing bought, booked or sent.

## 1. Feed: what Krish told the orb

Call `read_life_bank` with tag `loz_likes`, then `together` (limit 100 each).
If the tool is missing or a read fails, change nothing and stop with one line
saying so. For each item whose observation id (`orb-<first 12 characters of
the item id>`, or `together-<same>`) is not in `data/points.jsonl`:

- add the observation: a short paraphrase, `evidence` "Control Centre
  life_bank <item id>", `observed` the item's date;
- add the nodes it names to `data/graph/entities.jsonl` (`<type>:<slug>`,
  types in `lozlikes/graph.py` TYPES), reusing a node that already exists;
- add the links: `person:loz likes <node>` (or `dislikes`, `values`, `needs`
  with a `scope` for a rule), basis `observed`, evidence the observation id;
  and the structure the note states (`is_a` a category, `from` a place, `has`
  a colour, material, style or era, `by` an artist or maker), also `observed`.

A together item comes in only when it says what she likes, enjoys, dislikes
or needs. Reactions count most: "she loved it" or "not for her" about a gift
is a `likes` or `dislikes` link on that gift's node.

## 2. Expand: research what the graph knows least about

Run `python3 -m lozlikes build` and read "Research next" in GRAPH.md. For each
listed node, at most five a run, research with web search:

- what it is: its category, where it is from, its colours, materials, style
  and era, as `researched` links whose evidence is the source URL;
- up to three lookalikes: things someone who loves it would love, each a new
  node with a `similar_to` link, researched, with the URL that supports it.

Unknown stays unknown. Never add a link a source does not support; general
knowledge you are sure of may go in as `inferred` with the reason in words.
Never research her: only the things she likes.

## 3. Ideate: turn the best seeds into gifts

Rebuild, then read "Seeds" in IDEAS.md (crossovers, bridges, lookalikes,
themes). Turn up to five of the strongest into concrete ideas in
`data/ideas.jsonl`: a real thing, place or experience, linked to every node it
draws on, with a `url` where one exists, `by` "weekly-run" and today's date.
An idea in a category with a rule (food needs gluten free) must link the rule's
node or it is ruled out.

## 4. Check and commit

`python3 -m pytest -q`, `python3 -m lozlikes check`, `python3 -m lozlikes
build`. Commit "data: weekly graph growth" and push to
`claude/intelligent-carson-ecfyhh`. End with one line of counts only: items
read, observations, nodes and links added, ideas added.
