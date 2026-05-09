# From Books to Agents: Applying XP, TDD, and DDD to AI-Driven Development

## The Problem

Point an AI coding agent at a 20,000-file codebase. Ask it to add a feature. Watch it fail.

Not because it can't code. Because it doesn't understand the system it's modifying.

We tested this on Sentry (getsentry/sentry — Django + React, 20K files). The prompt: "Add Microsoft Teams as a new notification channel for Sentry alerts."

**What the agent got wrong without domain context:**
- Assumed MS Teams needed to be "added" — it's already fully integrated
- Proposed building things that already exist (card builders, webhook handlers, alert handlers)
- Invented new abstractions (TagRenderer, NotesRenderer) that don't exist in the codebase
- Created a horizontal "write all tests" issue — no end-to-end value

**What actually needed to happen:**
- MS Teams integration already works — issue alerts, metric alerts, all of it
- The real gap: `send_notification_with_threading` raises `NotImplementedError`
- Threaded replies (grouping follow-up alerts under the original notification) are unimplemented
- The fix is implementing reply-to-message using Bot Framework's `replyToId`, not adding a new channel

Same prompt. Same agent. Same token budget. Wrong problem entirely.

## The Approach

We built six skills — small instruction files (under 15 lines each) that steer agent behavior through a pipeline:

```
/scope        →  Identify relevant code paths from a requirement (replaces manual folder selection)
/spike        →  Explore uncertainty through questioning (XP Spike, DDD Knowledge Crunching)
/model        →  Capture spec with shared vocabulary (DDD Model-Driven Design)
/tracer       →  Slice into vertical end-to-end pieces (PP Tracer Bullets)
/tdd          →  Implement per slice (Kent Beck Red-Green-Refactor)
ralph         →  Unattended loop that picks AFK issues and runs /tdd
```

Supporting infrastructure:
```
/graphify .   →  Build knowledge graph from code (tree-sitter AST + community detection)
/crunch       →  Extract hidden coupling into preloaded context files (called by /scope)
```

Each skill maps directly to book concepts:

| Skill | Source |
|-------|--------|
| `/scope` | DDD Ch 1: Knowledge Crunching + Pragmatic Programmer: "Know Your Context" |
| `/spike` | XP Ch 7: Spike — "reduce risk before committing" |
| `/model` | DDD Ch 3: Model-Driven Design, Ch 2: Ubiquitous Language |
| `/tracer` | PP Ch 10: Tracer Bullets — "thin slices through all layers" |
| `/tdd` | TDD: Starter Test, One Step Test, Fake It, Triangulate |
| `/crunch` | DDD Ch 1: Knowledge Crunching — "distill implicit knowledge into explicit models" |

## What a Skill Looks Like

The entire `/spike` skill:

```markdown
---
name: spike
description: XP Spike + DDD Knowledge Crunching. Explore uncertainty
through relentless questioning until shared understanding.
---

Interview me relentlessly about every aspect of this plan until we
reach a shared understanding. Walk down each branch of the design
tree, resolving dependencies one-by-one. For each question, provide
your recommended answer.

Ask the questions one at a time.

If a question can be answered by exploring the codebase, explore
the codebase instead.

Challenge assumptions directly. If the plan has a flaw, name it.
Discard bad paths early.
```

11 lines. No explanation of what a Spike is — the LLM already knows. Only what it would get wrong without the instruction: "challenge assumptions", "discard bad paths", "explore codebase instead of asking."

## The Innovation: /scope

The gap in existing AI dev workflows: agents start every task cold. They grep, read files, guess at what's relevant. On a 20K-file codebase, they either read too little (miss hidden coupling) or too much (blow the context window).

`/scope` takes a requirement in plain English and identifies the smallest set of directories that covers the feature surface — primary modules, dependencies, and co-change partners. Then it runs graphify (tree-sitter AST + Leiden clustering, no LLM cost) and crunch (Evans' Knowledge Crunching) on just that scope.

**Input:** "Implement notification threading for MS Teams"

**Scope identified:** 4 directories, ~180 files (out of 20K):
```
Primary:    notifications/platform/ (threading service, provider lifecycle)
Touches:    integrations/msteams/ (client, card builder)
            integrations/messaging/ (shared spec interface)
            incidents/ (alert dispatch, action handlers)
```

**Output per domain (max 10 lines, written to AGENTS.md):**

```
- send_notification_with_threading raises NotImplementedError — this is THE gap.
- Threading uses replyToId on the Bot Framework API, not timestamps like Slack.
- ProviderThreadingContext is the base. Slack adds thread_ts. MS Teams needs reply_to_id.
- SendSuccessResult.provider_message_id stores the activity ID for reply chaining.
```

Four lines per domain. Preloaded at session start. The agent found the real gap — not "add MS Teams" (already done) but "threading is unimplemented" — because `/scope` gave it the coupling context to see what's actually missing.

## A/B Test Results

Same prompt, same codebase, same model (Claude Opus), same token budget:

| | Without book-based skills | With book-based skills |
|--|--|--|
| **Identified correct problem** | No (tried to "add" an existing integration) | Yes (threading is unimplemented) |
| **Shared vocabulary** | None defined | 8 domain terms |
| **First slice proves architecture** | No (adds a form field) | Yes (captures activity ID, proves send lifecycle) |
| **Horizontal test-only issue** | Yes | No — tests inside each slice |
| **Invented unnecessary abstractions** | 2 (TagRenderer, NotesRenderer) | 0 (uses existing ProviderThreadingContext) |
| **Slices ordered known→unknown** | No | Yes |

The `/model` skill produced this Ubiquitous Language section:

```
- Activity ID: Bot Framework's unique message identifier. Returned on send, used as replyToId.
- Thread Context: provider-specific data needed to reply within a thread.
- Provider Message ID: activity ID stored after first send, enabling future replies.
- Notification Target: where to deliver (channel ID + integration reference).
- Send Result: outcome of a send — success with message ID, or failure with status.
```

Every downstream agent — including the unattended `/tdd` loop — uses these exact terms. No ambiguity. No rediscovery.

The `/tracer` skill produced this ordering:

```
001 - Capture activity ID (proves send lifecycle returns message ID)
002 - Client reply method + threading context (adds replyToId capability)
003 - Provider threading dispatch (wires thread_context into send)
004 - Graceful fallback (thread failure → new message, not crash)
005 - Feature flag registration (gating for gradual rollout)
```

Known to unknown. First slice can be verified in isolation. Each slice is vertical — touches provider, client, and tests together.

## The Unattended Loop

After `/tracer` produces issues, `ralph` (an AFK agent loop) picks them up:

```bash
#!/bin/bash
for ((i=1; i<=$1; i++)); do
  commits=$(git log -n 5 --format="%H%n%ad%n%B---" --date=short)
  issues=$(cat issues/*.md)
  claude --print "$commits $issues $prompt"
  # agent picks ONE AFK issue → /tdd → commits → moves to done/
  # stops when output contains "NO MORE TASKS"
done
```

Each iteration: read issues → pick one → red-green-refactor → commit → move to done. No human. The agent discovers the correct feedback commands (pytest, mypy, whatever the project uses) from AGENTS.md. It has preloaded coupling context from `/scope`, a spec with shared vocabulary from `/model`, and properly ordered slices from `/tracer`.

We verified this on slice 001: ralph's prompt gives it everything needed to write the RED test (`send()` returns `SendSuccessResult` with `provider_message_id`), implement GREEN (extract `id` from `client.send_card()` response), and skip REFACTOR (nothing to clean up). The remaining 4 slices are queued as issue files, ordered by dependency.

## Why Small Skills Beat Long Prompts

AI agents have a fixed context window. Instructions compete with the actual task for space. We call this the "smart zone" problem:

- 200K token window
- System prompt + tools: ~10K
- Skill instructions: X tokens
- **Remaining = what's available for the actual work**

If your skill is 500 tokens of instructions, the agent has budget to hold files, tests, and problem context. If your skill is 5,000 tokens of explanation, examples, and teaching — you've pushed the task into the dumb zone.

Our skills total ~500 tokens combined. They work because:

1. Don't explain concepts the LLM already knows
2. Don't include examples of patterns it's seen in training
3. Only include what would trip it up without the instruction
4. Book references live in the `description` field (for matching), not in the body (which eats context)

## The Pipeline

```
NEW FEATURE REQUEST
│
├── /scope               (identify relevant code + build domain context)
│   ├── graphify         (tree-sitter AST + Leiden clustering → graph)
│   └── crunch           (graph → AGENTS.md coupling guides)
│
│   Agent now has scoped, preloaded understanding
│
├── /spike               (explore, question, challenge assumptions)
├── /model               (capture spec + ubiquitous language)
├── /tracer              (slice into vertical tracer bullets)
└── ralph/afk.sh N       (unattended: pick issue → /tdd → commit → next)
```

One phase per feature: scope → understand → deliver. The books told us this 20 years ago. We just gave the agent the same discipline.

## What We Learned

1. **The wrong problem is worse than bad code.** The no-skills run produced clean code for adding an integration that already exists. Quality of implementation doesn't matter when you're building the wrong thing.

2. **Structural analysis is free, understanding is expensive.** Graphify builds a 144K-node graph with zero LLM cost (tree-sitter + Leiden). The expensive part is turning structure into actionable "what would trip you up" — that's what crunch does, and it's still cheap (one LLM call per domain, not per file).

3. **Ubiquitous Language isn't academic — it's a cache key.** When the spec says "Activity ID" and the code says `provider_message_id` and the tests say `activity_id`, there's zero translation cost between planning and implementation.

4. **Vertical slicing isn't optional for agents.** A horizontal "write all tests" issue requires the agent to predict behavior before implementing it. It will predict wrong. Vertical: write one test, implement, learn, repeat.

5. **"Known to unknown" ordering prevents cascading failures.** First slice proves the send lifecycle captures an ID. If that fails, you haven't wasted 4 slices building reply logic on top of it.

6. **Agents need scoping, not just instructions.** The breakthrough wasn't telling the agent "use TDD" — it was giving it 180 files instead of 20,000, with 4 lines of coupling context per domain. Discipline without context is guessing politely.

---

*Skills, test results, and the scope.py/crunch.py scripts are at [repo]. Built on: Extreme Programming Explained (Beck, 2004), Test-Driven Development by Example (Beck, 2002), Domain-Driven Design (Evans, 2003), The Pragmatic Programmer (Hunt & Thomas, 1999).*
