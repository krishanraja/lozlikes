# What was known about Loz, and where (audit of 21 December 2026)

Every place in Control Centre and Lozatron that could hold a clue, what it held,
and what became a data point. Read this before collecting again, so nothing is
searched twice and nothing is double counted.

**Since the audit, the same day:** Krish opened the idea bank, so the Loz likes
notes are in as `orb` observations; Krish's own accounts (`krish-said`) and her
wardrobe labels (`wardrobe`) were added; the Lozatron collector was switched off
in `config.json`. The tables below are corrected for that. What is on file now is
in GRAPH.md.

## Control Centre (`krishanraja/control-center`, private)

| Place | What it holds | Became |
|---|---|---|
| The idea bank, `life_bank` (the orb and the Stream file there). Tags `loz_likes` ("what Loz likes, gift ideas for her") and `together` | 17 open bank items since 29 November 2026, plus 11 private reflections. Every word and every tag is sealed by the vault (ADR-047), and only `read_life_bank` opens them | Nine `orb` observations from the Loz likes tag; the two `together` items were money planning and were skipped. See `docs/vault-feed.md` |
| Engagement party planning workflows, `scripts/n8n/krish-engagement-party-food-lock-sheet-writer.workflow.json` and `scripts/n8n/util-anna-call-agenda-rebuild.workflow.json` (August 2026) | Her gluten intolerance (not coeliac), her butcher paper idea, her lead on the decor, her ownership of the load-in schedule, the party itself | `ep-*` points |
| Her contact record (`contacts`, `contact_intelligence`, two rows for Lauren Thermos, both do not contact) | Location, education, career, skills, two public LinkedIn posts in her own words, industry events | `pp-*` points |
| `said_parts` (what he said before the bank existed) | Nothing naming Loz or Lauren | Nothing |
| The filer's rules, `api/_say.ts` and `src/lib/lifeBank.ts` | How a Loz note is tagged: Loz with no venture goes to the bank, tag `together` unless `loz_likes` fits | The feed's contract |

Not read, on purpose: the contact record's address, phone and social handles,
and the private reflections lane, which is his alone.

## Lozatron (`krishanraja/lozatron`, public)

| Place | What it holds | Became |
|---|---|---|
| Her preference brief, quoted in `src/lozatron/core.py`, `analyst.py` and the README | What she wants from work news: the business of creators, deals, monetization, media business mechanics; and her voice rules: lead with the point, no em dashes | `lz-*` points, at weight 0.2 |
| Her taps, `lozatron.signals` (read through `public.loz_recent_signals`) | 10 taps, all on 6 October 2026, and every one from the build session testing the buttons. No tap from her has been recorded since | Nothing. `ignore_before` in `config.json` drops that day. The collector is off, so new taps are not read until it is switched on (`config.json`, `lozatron`) |
| The brief archive, `lozatron.briefs` | Empty (`LOZ_ARCHIVE` is off) | Nothing |

## Gaps no source fills yet

Her birthday, what she reads for pleasure, more foods she loves or would never
choose, and the open questions at the end of GRAPH.md. Brands, sizes and what she
wears were gaps at the audit and are now on file. Only Krish can fill the rest:
tell the orb, tagged Loz likes.
