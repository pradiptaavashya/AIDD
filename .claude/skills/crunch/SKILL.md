---
name: crunch
description: DDD Knowledge Crunching. Turn graphify graph into per-domain AGENTS.md files exposing hidden coupling and cross-context bridges. Use after /graphify. Not needed if you used /scope (which runs crunch internally).
---

Note: `/scope` already runs crunch. Only use this standalone if you ran `/graphify` manually.

Requires `graphify-out/graph.json`. Run `/graphify` first if missing.

1. Run: `python3 .claude/skills/crunch/crunch.py graphify-out/graph.json`
2. For each `crunch-out/{domain}.json`, write an AGENTS.md in that directory:
   - Only hidden coupling, mandatory co-changes, non-obvious flow
   - Max 10 lines. Skip if nothing surprising.
3. Add `@path/AGENTS.md` references to top-level AGENTS.md.

Never explain what something IS. Only what would trip up an agent working blind.
