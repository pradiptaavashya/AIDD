---
name: tracer
description: Pragmatic Programmer Tracer Bullets. Slice a spec into thin end-to-end vertical slices through all layers. Use when user wants to break a spec into concrete tasks.
---

Break spec into Tracer Bullets — thin vertical slices cutting through ALL layers end-to-end. Not horizontal slices. Not prototypes (those get thrown away).

1. Read the spec (ask for path if not in context).
2. Draft slices. Each slice is demoable on its own, cuts schema→API→UI→tests.
   - Mark HITL (needs human decision) or AFK (agent can do alone). Prefer AFK.
   - Order from known to unknown. First bullet = simplest path proving architecture works.
3. Present to user. Iterate until approved.
4. Write `issues/NNN-short-title.md` per slice:

## Parent Spec
## What to build (end-to-end behavior, not layer-by-layer)
## Acceptance criteria
## Blocked by
## Stories addressed
