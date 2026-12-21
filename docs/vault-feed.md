# The vault feed: Krish's Loz likes notes into this repository

## Why this needs his decision first

What he tells the orb about Loz is filed in Control Centre's idea bank under the
tags `loz_likes` and `together`, and every word is sealed by the vault
(ADR-047). Only Control Centre's production runtime holds the key. The only
reader a Claude session has is the connector tool `read_life_bank`, and its own
rule says what it returns is never copied into a repository. lozlikes is a
private repository, and the bank's founding ruling only forbids a public one,
but the tool's rule is stricter, so this waits on Krish:

1. **Opt in.** On the Control Centre connector page, press "Let Claude read my
   idea bank (not my private notes)". That turns on `read_life_bank` for his
   claude.ai link, which Claude Code cloud and scheduled sessions share.
2. **Rule on what may be kept here.** Either his words go into
   `data/points.jsonl` as he said them (private repository), or only a
   paraphrase and the facets go in, with the bank item's id as evidence. The
   ruling goes in the commit body as `Ruling (Krish, YYYY-MM-DD): ...`.

## Recommended route: a weekly scheduled Claude session

No new reader of the vault, no new key. Once he has opted in and ruled, a
scheduled task starts a fresh Claude Code session each Monday at 06:47 UTC,
half an hour before this repository's workflow runs, with this prompt:

> In krishanraja/lozlikes, follow AGENTS.md. This is Krish's private life:
> report nothing to Control Centre's activity log. Call `read_life_bank` with
> tag `loz_likes`, then with tag `together`, limit 100 each. For each item whose
> point id (`orb-<first 12 characters of the item id>` for loz_likes,
> `together-<same>` for together) is not already in data/points.jsonl, append
> one point: source `orb` or `together`; kind `like`, `dislike`, `fact` or
> `constraint` as the item says; facets only from FACETS in lozlikes/points.py
> (add a facet there first if none fits, with a test); text per Krish's ruling
> in docs/vault-feed.md; evidence `Control Centre life_bank <item id>`;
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
