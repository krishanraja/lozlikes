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
- **Running.** Two Claude Code sessions have this repository on `main`, the
  Control Center connector, and Auto mode, so nothing stops to ask:
  - "lozlikes: weekly feed (main)" (session_013nodCYgj2HAGp2uX1FWTX5, Sonnet),
    woken each Monday at 06:47 UTC by the scheduled task "lozlikes: weekly
    additions" (trig_01EbZv1EpbVb6Co5fFYnxeLm). Additions only
    (docs/weekly-run.md).
  - "lozlikes: ideas (main)" (session_013nodCXk4R98zMNxoUpLmCG), woken only
    when Krish runs "lozlikes: ideas now" (trig_01M6ogzcXf1R3hxR6GZBVNtk, no
    schedule). One pass under a ceiling (docs/ideate.md).
  A scheduled task that starts a fresh session cannot reach this private
  repository, which is why both wake a session that has it. Every earlier
  task is switched off and every earlier session archived.
- **Do not make a new claude.ai connector link** on the connector page: it
  switches off the old link and the idea bank permission with it. If one is
  ever made, put it into claude.ai and press the idea bank button again.

## The route: a weekly scheduled Claude session

No new reader of the vault, no new key. The steps the session follows each
Monday are in docs/weekly-run.md: feed the new notes into the graph, check and
commit. It does no research and writes no ideas; those run only when Krish asks
(docs/ideate.md).

## The alternative: a read route for GitHub Actions

A Control Centre route, for example `GET /api/life/loz-likes`, on a bearer
token held only in this repository's Actions secrets, returning only the two
tags. It would let `lozlikes collect` read the notes directly. It is a new
reader of the vault, so it needs ADR-047 amended and the one-vault guard
(`scripts/check-one-vault.mts`, rule 3) extended, which is Krish's call and more
surface to defend. Recommended only if the scheduled session proves unreliable.
