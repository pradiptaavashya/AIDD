---
name: tdd
description: Kent Beck TDD. Red-Green-Refactor, Fake It, Triangulate, Obvious Implementation, One Step Test, Starter Test. Use when user wants test-driven development.
---

RED → GREEN → REFACTOR. One test at a time. Vertical, not horizontal.

1. Test List — behaviors to verify, ordered known-to-unknown.
2. Starter Test — simplest case proving the path works. RED then GREEN.
3. One Step Test — pick next from list. Go GREEN using:
   - Fake It: unsure of implementation → return constant, replace with variables
   - Triangulate: unsure of abstraction → add second example, then generalize
   - Obvious Implementation: confident → type the real thing
   Drop back to Fake It on unexpected red bar.
4. Refactor only when GREEN. Never while RED.

Rules:
- Test through public interfaces only. Mock only at system boundaries.
- Stuck → smaller Child Test. Lost → Do Over (discard, restart fresh).
- Each cycle: what did I learn? Let that pick the next test.

See [tests.md](tests.md), [mocking.md](mocking.md), [deep-modules.md](deep-modules.md), [refactoring.md](refactoring.md).
