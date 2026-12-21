# The vault feed: Krish's Loz likes notes into this repository

## Where it stands (21 December 2026)

- **Opted in.** Krish pressed "Let Claude read my idea bank (not my private
  notes)" on the connector page, so `read_life_bank` is on for his claude.ai
  link, which Claude Code cloud and scheduled sessions share. A session only
  sees the tool if it connected after the press.
- **How it is kept here.** Krish asked Claude to sort the rest, so Claude chose
  the conservative form: each item comes in as a short paraphrase of what it
  tells us about Loz, as graph nodes and links with the bank item's id as evidence, never his
  exact words. He can change that; record it as `Ruling (Krish, ...)` if he does.
- **Running.** The Claude Code session "lozlikes: Loz likes feed"
  (session_013nodCbNBtth9T6Mg46ZNKs, which has this repository and the Control
  Center connector) did the first read on 21 December 2026: 9 Loz likes items
  and 2 together items read, 9 points and 7 ideas added. The scheduled task
  "lozlikes: weekly Loz likes feed" (trig_0129KsyW1vycKueA5EE9ktfg) wakes that
  same session each Monday at 06:47 UTC. A scheduled task that starts a fresh
  session cannot reach this private repository, which is why the first task
  (trig_01ELwbnKK99xzrxY3qKDG3sh) is switched off.
- **Do not make a new claude.ai connector link** on the connector page: it
  switches off the old link and the idea bank permission with it. If one is
  ever made, put it into claude.ai and press the idea bank button again.

## The route: a weekly scheduled Claude session

No new reader of the vault, no new key. The steps the session follows each
Monday are in docs/weekly-run.md: feed the new notes into the graph, research
what it knows least about, ideate, check and commit.

## The alternative: a read route for GitHub Actions

A Control Centre route, for example `GET /api/life/loz-likes`, on a bearer
token held only in this repository's Actions secrets, returning only the two
tags. It would let `lozlikes collect` read the notes directly. It is a new
reader of the vault, so it needs ADR-047 amended and the one-vault guard
(`scripts/check-one-vault.mts`, rule 3) extended, which is Krish's call and more
surface to defend. Recommended only if the scheduled session proves unreliable.
