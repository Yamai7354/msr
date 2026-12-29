# MSR-SETUP-002 — Package structure

- Status: Done
- Depends on: MSR-SETUP-001
- Specification: [Setup index](README.md), [MSR-001](../MSR-001.md), [backlog](../../tickets.md)

## Deliverable

Python package `msr` with a CLI smoke entry. Standard library only for runtime dependencies. No MAR, KGK, MCR, MAP, or NOESIS imports. No simulation mechanisms.

## Acceptance

- [x] `src/msr` imports as `msr`
- [x] `msr --help` and `msr --version` exit cleanly
- [x] Package metadata declares no sibling path dependencies
- [x] CLI does not compile worlds, advance time, or mutate state

## Evidence

`uv pip list` showed `msr==0.0.0` with no sibling distributions. `uv run msr --help` and `uv run msr --version` exited 0. See [setup verification](../../reports/setup-verification.md).
