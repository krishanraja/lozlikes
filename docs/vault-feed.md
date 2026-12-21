# The vault feed: Krish's Loz likes notes into this repository

## Where it stands (21 December 2026)

- **Opted in.** Krish pressed "Let Claude read my idea bank (not my private
  notes)" on the connector page, so `read_life_bank` is on for his claude.ai
  link, which Claude Code cloud and scheduled sessions share. A session only
  sees the tool if it connected after the press.
- **How it is kept here.** Krish asked Claude to sort the rest, so Claude chose
  the conservative form: each item comes in as a short paraphrase of what it
  tells us about Loz, with facets and the bank item's id as evidence, never his
  exact words. He can change that; record it as `Ruling (Krish, ...)` if he does.
- **Running.** A scheduled task starts a fresh session each Monday at 06:47 UTC
  with the prompt below, half an hour before this repository's workflow.

## The route: a weekly scheduled Claude session

No new reader of the vault, no new key. The scheduled task's prompt, in
substance (the task itself holds the exact text):

> In krishanraja/lozlikes, follow AGENTS.md. This is Krish's private life:
> report nothing to Control Centre's activity log. Call `read_life_bank` with
> tag `loz_likes`, then with tag `together`, limit 100 each. For each item whose
> point id (`orb-<first 12 characters of the item id>` for loz_likes,
> `together-<same>` for together) is not already in data/points.jsonl, append
> one point: source `orb` or `together`; kind `like`, `dislike`, `fact` or
> `constraint` as the item says; facets only from FACETS in lozlikes/points.py
> (add a facet there first if none fits, with a test); text a short
> paraphrase of what it tells us about Loz, never his exact words; evidence `Control Centre life_bank <item id>`;
> observed the item's created_at date. If the read fails, say so and stop:
> never guess what the bank holds. Run `pytest -q` and
> `python -m lozlikes build`, commit `data: Loz likes from the orb`, push. Never
> print what the items say.

The push starts the workflow, which validates and re-ranks.

## The alternative: a read route for GitHub Actions

A Control Centre route, for example `GET /api/life/loz-likes`, on a bearer
token held only in this repository's Actions secrets, returning only the two
tags. It would let `lozlikes collect` read the notes directly. It is a new
reader of the vault, so it needs ADR-047 amended and the one-vault guard
(`scripts/check-one-vault.mts`, rule 3) extended, which is Krish's call and more
surface to defend. Recommended only if the scheduled session proves unreliable.
