---
repo: krishanraja/lozlikes
product: lozlikes
as_of: 2026-12-21
lifecycle: live
state_doc: README.md
truth_files: [data/points.jsonl, config.json]
---

# lozlikes: where it is right now

## What it is

A private graph of Loz that turns what Krish knows about her into gifts worth
giving. It grows every week and any AI tool can use it by reading one file,
BRIEF.md.

## Where it is right now (as of 2026-12-21)

Objective (Krish, 2026-12-21): a graph of Loz that gets more powerful over
time and powers ideation. Krish has not set a number. The one proposed in
AGENTS.md, first-hand links, reads 62 on 21 December 2026
(`first_hand` in state/history.jsonl).

Live on `main`: 50 observations, 108 nodes, 185 links, an eleven-statement
portrait of who she is, a critic, 54 ideas (12 ruled out with reasons), and
BRIEF.md, the one file any AI tool reads with no code. Until 25 December 2026
BRIEF.md opens with "Right now: Christmas Day 2026" (data/occasion.json): the
situation, the rules for this trip, the shortlist with shops, prices and hours,
and what Krish wants back. The weekly feed adds Krish's orb notes every Monday;
ideas run only when he asks.

## What is next and what is waiting on Krish

- Next (2026-12-21): Krish buys the Christmas gifts in London on 22 and 23
  December from the "Right now" section of BRIEF.md (any AI tool can plan the
  route from it). Proof: the gifts are bought, and after Christmas Day a session
  records what Krish gave her and how she reacted as a link on each gift's node,
  then removes or replaces data/occasion.json.
- Hold: the number. Krish clears it by saying yes to the proposal in AGENTS.md or
  naming another; a session then records the ruling there.
- Hold: the questions at the end of GRAPH.md. Krish clears each by telling the
  orb, tagged Loz likes; the Monday run adds the answer.
- Hold: Lozatron taps, off. The buttons are only in the emailed brief, which is
  itself switched off (checked 2026-12-21), so no tap can arrive. It clears when
  that email is back and she taps; a session then switches the collector on as
  config.json says.
- Optional: delete the old branch `claude/intelligent-carson-ecfyhh`. Everything
  on it is on `main`.
- North Star check (2026-12-21): holds.

## Read next

- `BRIEF.md`, `AGENTS.md`, `docs/weekly-run.md`, `docs/ideate.md`, `docs/vault-feed.md`.
