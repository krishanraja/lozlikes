# Ideas, only when Krish asks

Krish asks for ideas when he needs them: by running the scheduled task
"lozlikes: ideas now" from his routines page, or by asking any Claude session
to fire it. It wakes the session "lozlikes: ideas (main)" to do one pass of
this, and then stops.

## The ceiling

One pass. At most **5 web lookups** and at most **5 new ideas**. No loops, no
second pass, no subagents. When the ceiling is reached, stop and commit what
there is. This keeps a run to a small, predictable share of his Claude usage.

## The pass

1. **Feed first:** steps 1 to 4 of docs/weekly-run.md, so the newest notes count.
2. **Read who she is.** Rebuild, then read GRAPH.md, "Who she is", and every
   observation. Revise the portrait (data/portrait.jsonl, and `signals` links
   in data/graph/edges.jsonl) only where the evidence supports it: a new
   statement needs at least two things she likes behind it, each `signals`
   link carries its reasoning, and a statement the evidence now contradicts is
   lowered or removed. Never go beyond the evidence; a hunch stays a question.
3. **Research, within the ceiling.** Spend lookups only where they make an
   idea better: what a thing she loves is really like (a maker's style, its
   peers), never about her.
4. **Ideate from who she is.** Write up to 5 ideas into data/ideas.jsonl. Each:
   - serves at least one portrait statement (link the `portrait:` node) and
     says in `why`, in one plain sentence, what it answers in her;
   - is something she would plausibly choose herself, done better: one idea,
     one reason;
   - passes the critic in `lozlikes/ideate.py`: no mash-ups (never glue two of
     her likes into one object, such as a green Catbird piece), likes kept in
     their context, her rules kept (food is gluten free), nothing she dislikes,
     nothing on the rejected list;
   - is specific and real: a named thing, place or experience, with a `url`
     where one exists.
   Read "Ruled out, and why" in IDEAS.md first, and never propose a rejected
   idea again in other words.
5. `python3 -m pytest -q`, `python3 -m lozlikes check`, `python3 -m lozlikes
   build`. Commit "ideas: on-demand pass" and push. End with the new top five
   ideas, one line each, for Krish.
