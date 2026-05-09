---
name: scope
description: Context-aware entry point. Takes a requirement, identifies relevant codebase modules, runs graphify+crunch on just those paths. Use before /spike when starting a new feature on a large codebase.
---

Takes a requirement and scopes the knowledge pipeline to what matters. Replaces `/graphify` + `/crunch` — you don't need to run those separately.

1. Get the requirement. If not in context, ask: "What are you building?"

2. Find the codebase root. Look for the largest source tree (check for `src/`, `app/`, `lib/`, or the deepest git root). Set as TARGET.

3. Identify relevant paths using TWO strategies:

   **If `graphify-out/graph.json` exists** (warm start — graph already built):
   ```bash
   python3 .claude/skills/scope/scope.py "THE REQUIREMENT" TARGET
   ```
   Read `.scope.json` output. The graph gives precise, dependency-aware scoping.

   **If no graph exists** (cold start):
   Extract domain terms from the requirement, then grep for them:
   ```bash
   grep -rl "term1\|term2\|term3" TARGET --include="*.py" --include="*.ts" --include="*.go" -l | sed 's|/[^/]*$||' | sort | uniq -c | sort -rn | head -15
   ```
   Also check directory names for term matches:
   ```bash
   find TARGET -maxdepth 3 -type d | grep -i "term1\|term2\|term3"
   ```

4. Identify the scope — the smallest set of directories that covers:
   - Where the feature will live (primary modules)
   - What it touches (dependencies, co-change partners)
   - Keep under 200 files. If over, narrow by depth or subdirectory.

5. Show the user:
   ```
   Scope for: "<requirement summary>"
   
   Primary:    path/to/main/module (N files)
   Touches:    path/to/dep1 (N files), path/to/dep2 (N files)
   Total:      ~N files
   ```
   Ask: "Run graphify on this scope?" If no, iterate.

6. Run `/graphify <scoped_path>`. If multiple disconnected paths, use their common ancestor.

7. Run crunch:
   ```bash
   python3 .claude/skills/crunch/crunch.py graphify-out/graph.json
   ```

8. For each `crunch-out/{domain}.json`, write an AGENTS.md (max 10 lines, only hidden coupling).

9. Report: "Context loaded. Ready for /spike." Show which domains were crunched and their god nodes.
