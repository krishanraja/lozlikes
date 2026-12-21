# lozlikes

A graph of Loz that gets more powerful over time and powers gift ideation. Private.

**AI tools: read [BRIEF.md](BRIEF.md).** It is the one file you need to suggest
good gifts for Loz, rebuilt from the graph every week. When Krish is shopping
for a moment, its first section, "Right now", says what he needs.

- **The ideas, and what to explore next:** [IDEAS.md](IDEAS.md)
- **Who she is, the graph, and questions for Krish:** [GRAPH.md](GRAPH.md)
- **How it grows each week:** [docs/weekly-run.md](docs/weekly-run.md); **ideas on demand:** [docs/ideate.md](docs/ideate.md)
- **Where the first knowledge came from:** [docs/sources-audit.md](docs/sources-audit.md)

## How it works

Everything known about her is an observation with its source. What it means is
a graph: Loz likes Catbird, Catbird is jewellery from New York; Chase is a 1978
disco track; disco balls are 1970s too. Every link says whether she said it,
Krish confirmed it, a source supports it, or it is an inference.

On top of the graph sits her **portrait**: what her likes say about who she
is (considered, pared-back style; simplicity with an edge; playful; designs for
others and rarely gets to be the guest; says it straight), each statement held
up by the likes behind it and their reasoning. Ideas must serve the portrait,
and a critic rules out the mechanical ones: no gluing two of her likes into
one object, a like kept in the context it holds in (green is her colour in
glass, not in jewellery), her rules kept.

Every Monday a light run adds Krish's new orb notes and nothing else. Ideas,
with research, run only when he asks (docs/ideate.md), under a ceiling, so the
graph grows weekly without spending his Claude usage on ideas he did not ask
for.

| Source | Weight | How it arrives |
|---|---|---|
| Krish's own orb notes, tag Loz likes | 1.0 | The weekly run |
| Engagement party planning: her choices | 0.7 | Seeded by hand |
| Things they did together, tag together | 0.6 | The weekly run |
| Her public work profile and posts | 0.4 | Seeded by hand |
| Lozatron, her work news brief | 0.2 | Seeded by hand; the collector is off until she taps |

Nothing here buys, books or sends anything. See [AGENTS.md](AGENTS.md) for the walls.
