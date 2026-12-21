# lozlikes

A lookalike gift ideas model for Loz. Private.

It keeps everything known about what she likes as data points
(`data/points.jsonl`), each with where it was learned, folds them into a
profile weighted by how trustworthy the source is, and ranks gift ideas
(`data/candidates.json`) by how closely they match her. Constraints come
first: every food gift must be gluten free.

- **Read the ideas:** [IDEAS.md](IDEAS.md)
- **Read what is known and what is missing:** [PROFILE.md](PROFILE.md)
- **Where every point came from:** [docs/sources-audit.md](docs/sources-audit.md)
- **How Krish's orb notes get in:** [docs/vault-feed.md](docs/vault-feed.md)

## Sources and their weight

| Source | Weight | How it arrives |
|---|---|---|
| Krish's own orb notes, tag Loz likes | 1.0 | The vault feed (waiting on his opt-in and ruling) |
| Engagement party planning: her choices | 0.7 | Seeded by hand |
| Things they did together, tag together | 0.6 | The vault feed |
| Her public work profile and posts | 0.4 | Seeded by hand |
| Lozatron, her work news brief | 0.2 | Seeded by hand; the weekly collector is off until she taps |

The workflow (`.github/workflows/lozlikes.yml`) runs every Monday and on every
data push: it tests, collects, re-ranks and commits. It fails loudly, by name,
when a source is switched on but not wired.

Nothing here buys, books or sends anything. See [AGENTS.md](AGENTS.md) for the
walls.
