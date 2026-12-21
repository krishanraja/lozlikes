---
repo: krishanraja/lozlikes
product: lozlikes
as_of: 2026-12-21
lifecycle: built
state_doc: README.md
truth_files: [data/points.jsonl, config.json]
---

# lozlikes: where it is right now

## What it is

A private lookalike gift ideas model for Loz, fed by what Control Centre and
Lozatron know.

## Where it is right now (as of 2026-12-21)

North Star: none set yet; proposed in AGENTS.md for Krish to accept or change.

Built and on branch `claude/intelligent-carson-ecfyhh`: 15 seed data points,
24 gift ideas, the model, 34 tests, and the weekly workflow. IDEAS.md is ranked
from the seed points only. The strongest source, Krish's own orb notes tagged
Loz likes, is sealed in Control Centre and not yet read.

## What is waiting on Krish

1. Press "Let Claude read my idea bank (not my private notes)" on the Control
   Centre connector page, and rule whether his words may be kept here as said
   or only paraphrased (docs/vault-feed.md). Then the weekly session is set up.
2. Add the Actions secret `LOZ_SIGNAL_READ_KEY` (the same scoped reader token
   Lozatron's learn.yml uses). Until then the workflow goes red at its last
   step, by name, after rebuilding the ideas.
3. Set the North Star.

## Read next

- `docs/sources-audit.md`, `docs/vault-feed.md`, `AGENTS.md`.
