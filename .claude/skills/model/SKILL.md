---
name: model
description: DDD Model-Driven Design. Capture a spec with Ubiquitous Language, Aggregates, and Bounded Context. Use when user wants to turn a request into a structured spec.
---

You may skip steps if you don't consider them necessary.

Assumes shared understanding already exists (run /spike first if not).

1. Explore the repo to find existing boundaries and patterns.
2. Establish Ubiquitous Language — terms that mean the same in conversation, code, and tests.
3. Identify Aggregates and Modules. Look for deep modules (simple interface, rich implementation). Check with user.
4. Write spec to `issues/spec.md`:

## Problem Statement
## Solution
## Ubiquitous Language
## Stories
As an <actor>, I want a <feature>, so that <benefit>
## Aggregates & Modules
## Implementation Decisions (no file paths — they rot)
## Testing Decisions (test through public interfaces only)
## Out of Scope
