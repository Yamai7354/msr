# MSR documentation index

Standalone Modular Simulation Runtime at `E:\ai\msr`. Architecture revision 0.2 is approved. Contracts, protocol, packs, the compiler, coverage, the canonical store, and the staged action gateway are published. Atomic action commits are not implemented.

## Read first

1. [Project README](../README.md) — what this repository is and how to run the bootstrap checks
2. [Project charter](PROJECT_CHARTER.md) — destination, ownership, and assumptions
3. [Project status](PROJECT_STATUS.md) — current reality versus the intended runtime
4. [System map](SYSTEM_MAP.md) — intended shape and what exists today
5. [Current diagrams](DIAGRAMS.md) — implemented compile, bootstrap, store, and staging flows
6. [Agent rules](../AGENTS.md) — local operating constraints

## Preserved design bundle

These files were copied from the deferred NOESIS design handoff. Architecture revision 0.2 is now approved. The original proposal diagrams stay in the architecture document.

| Document | Role |
|---|---|
| [Design handoff](design-handoff.md) | Original README for the deferred MSR specification |
| [Source audit](audit.md) | Read-only evidence from NOESIS, MAR, KGK, MCR, and MAP |
| [Architecture](architecture.md) | Approved contracts, compiler, clocks, and integration boundaries |
| [Architecture approval](ARCHITECTURE_APPROVAL.md) | Owner approval and remaining V1 notes |
| [Ownership matrix](OWNERSHIP.md) | Finalized MSR-002 authority boundaries |
| [Implementation backlog](tickets.md) | MSR-001 through MSR-023, gates, and execution rules |
| [Implementation tickets](tickets/) | Individual MSR-001 through MSR-023 files |

## Implemented runtime

| Document | Role |
|---|---|
| [Protocol](PROTOCOL.md) | MSR-003 time, digest, identity, units, switches, invariants |
| [Packs](PACKS.md) | MSR-004 trusted mechanic-pack registry |
| [Compiler](COMPILER.md) | MSR-005 constitution compilation and applicability |
| [Coverage](COVERAGE.md) | MSR-006 coverage, review hash, and bootstrap plan |
| [Store](STORE.md) | MSR-007 SQLite persistence and atomic bootstrap |
| [Gateway](GATEWAY.md) | MSR-008 host-bound staged action resolution |
| [Diagrams](DIAGRAMS.md) | Current-state flow, sequence, isolation, and package maps |

## Current route

MSR-008 is complete. MSR-009 is next; atomic action commits are not implemented.

| Ticket | Purpose | Status |
|---|---|---|
| [Setup index](tickets/setup/README.md) | Dependency order and stop condition | Complete |
| [MSR-SETUP-001](tickets/setup/MSR-SETUP-001.md) | Repository | Done |
| [MSR-SETUP-002](tickets/setup/MSR-SETUP-002.md) | Package structure | Done |
| [MSR-SETUP-003](tickets/setup/MSR-SETUP-003.md) | Engineering rules | Done |
| [MSR-SETUP-004](tickets/setup/MSR-SETUP-004.md) | Documentation | Done |
| [MSR-SETUP-005](tickets/setup/MSR-SETUP-005.md) | Research organization | Done |
| [MSR-SETUP-006](tickets/setup/MSR-SETUP-006.md) | Isolated testing environment | Done |
| [MSR-SETUP-007](tickets/setup/MSR-SETUP-007.md) | Setup verification report | Done |
| [MSR-001](tickets/MSR-001.md) | Original bootstrap ticket; covered by setup | Done |
| [MSR-002](tickets/MSR-002.md) | Typed contracts and ownership matrix | Done |
| [MSR-003](tickets/MSR-003.md) | Time, serialization, switches, invariants | Done |
| [MSR-004](tickets/MSR-004.md) | Pack registry and handlers | Done |
| [MSR-005](tickets/MSR-005.md) | Constitution compiler | Done |
| [MSR-006](tickets/MSR-006.md) | Coverage report and bootstrap plan | Done |
| [MSR-007](tickets/MSR-007.md) | SQLite store and atomic bootstrap | Done |
| [MSR-007-HARDENING](tickets/MSR-007-HARDENING.md) | Foundation integrity corrections | Done |
| [MSR-008](tickets/MSR-008.md) | Staged action gateway | Done |
| [MSR-009](tickets/MSR-009.md) | Atomic action commits | Planned |

## Research and reports

- [Research register](../research/INDEX.md)
- [Setup verification report](reports/setup-verification.md)
- [MSR-002 contracts report](reports/msr-002-contracts.md)
- [MSR-003 protocol report](reports/msr-003-protocol.md)
- [MSR-004 pack report](reports/msr-004-packs.md)
- [MSR-005 compiler report](reports/msr-005-compiler.md)
- [MSR-006 coverage report](reports/msr-006-coverage.md)
- [MSR-007 store report](reports/msr-007-store.md)
- [Foundation hardening verification](reports/msr-007-hardening.md)
- [MSR-008 gateway verification](reports/msr-008-gateway.md)
- [Schema examples](../examples/contracts/README.md)
- [Pack examples](../examples/packs/README.md)
- [Course log](COURSE_LOG.md)
