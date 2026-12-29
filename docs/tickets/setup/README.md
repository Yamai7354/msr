# MSR setup tickets

**Date:** 2026-12-28  
**Scope:** Establish the standalone repository. Do not implement simulation mechanisms. Do not modify sibling projects. Stop after the setup verification report and wait for architecture approval before MSR-002.

These tickets were written at setup time because `docs/INDEX.md` and this setup index were requested as the route, and they were not present when the standalone directory first received the preserved design bundle. The acceptance criteria come from the owner's setup request, [MSR-001](../MSR-001.md), and the execution rules in [tickets.md](../../tickets.md).

## Dependency order

```text
MSR-SETUP-001 repository
    -> MSR-SETUP-002 package structure
    -> MSR-SETUP-003 engineering rules
    -> MSR-SETUP-004 documentation
    -> MSR-SETUP-005 research organization
    -> MSR-SETUP-006 isolated testing environment
    -> MSR-SETUP-007 setup verification report
    -> STOP; await architecture approval
    -> MSR-002 (not authorized yet)
```

| Ticket | Depends on | Deliverable | Status |
|---|---|---|---|
| [MSR-SETUP-001](MSR-SETUP-001.md) | none | Git repository, ignore rules, no credentials | Done |
| [MSR-SETUP-002](MSR-SETUP-002.md) | MSR-SETUP-001 | Python package `msr`, CLI smoke entry, no sibling imports | Done |
| [MSR-SETUP-003](MSR-SETUP-003.md) | MSR-SETUP-001 | Local engineering rules in `AGENTS.md` | Done |
| [MSR-SETUP-004](MSR-SETUP-004.md) | MSR-SETUP-001 | Documentation index, navigation docs, preserved proposals | Done |
| [MSR-SETUP-005](MSR-SETUP-005.md) | MSR-SETUP-004 | Research register that keeps the audit and open questions | Done |
| [MSR-SETUP-006](MSR-SETUP-006.md) | MSR-SETUP-002 | Isolated virtualenv, pytest, bootstrap tests | Done |
| [MSR-SETUP-007](MSR-SETUP-007.md) | MSR-SETUP-001 through 006 | Verification report and stop before MSR-002 | Done |

## Out of scope

- Typed `EnvironmentSpec` and other MSR-002 contracts
- Constitution compiler, SQLite world store, action gateway, clocks, packs
- Sibling adapters, NOESIS integration, live model calls
- Architecture approval

## Stop condition

After MSR-SETUP-007, report the evidence and wait. Do not start MSR-002 until the owner approves the proposed architecture.
