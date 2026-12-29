# MSR-SETUP-003 — Engineering rules

- Status: Done
- Depends on: MSR-SETUP-001
- Specification: [Setup index](README.md), [backlog](../../tickets.md), [architecture](../../architecture.md)

## Deliverable

Repository `AGENTS.md` with local commands, authority, fail-closed rules, and the stop before MSR-002.

## Acceptance

- [x] `AGENTS.md` names authoritative documents and commands
- [x] Rules forbid sibling imports, live inference, silent fallbacks, and simulation work before architecture approval
- [x] Rules preserve the architecture proposal and backlog as proposals until approved

## Evidence

[AGENTS.md](../../../AGENTS.md). See [setup verification](../../reports/setup-verification.md).
