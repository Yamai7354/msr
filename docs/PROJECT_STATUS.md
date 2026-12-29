# Project Status

## Current position

The standalone repository exists. Architecture revision 0.2 is approved. Contracts, protocol rules, packs, the compiler, coverage reports, bootstrap plans, the canonical SQLite store, and the staged action gateway are published. Atomic action commits and clock drivers are not implemented.

## Intended versus current composition

| Intended part | Current state |
|---|---|
| Standalone Python package | Package `msr` 0.6.0 with compiler, coverage, store, and staged gateway |
| Typed environment contracts | MSR-002 complete; schema version 1.0.0 |
| Time, digest, identity, switches, invariants | MSR-003 complete |
| Trusted pack registry | MSR-004 complete |
| Constitution compiler | MSR-005 complete |
| Coverage report and bootstrap plan | MSR-006 complete |
| Canonical SQLite store | MSR-007 complete |
| Foundation integrity corrections | MSR-007-HARDENING complete |
| Action gateway | MSR-008 complete; validated staging, no commits |
| Atomic action commits | Not started |
| Logical scheduler and clock drivers | Not started |
| Optional sibling adapters | Deferred and unauthorized |
| NOESIS integration | Out of scope |

## Current focus

MSR-008 is complete. Next ticket is MSR-009, pending owner authorization.

## Recent learning

MSR-008 stages actions only after host-grant, revision, constitution, capability, and law checks. A staged plan is not a receipt and does not change canonical state.

## Evidence and uncertainty

MSR-008 evidence is in [the gateway report](reports/msr-008-gateway.md): 147 passing tests. Current diagrams are in [DIAGRAMS.md](DIAGRAMS.md). Action commits, resource ledger, clock drivers, and live simulation remain unimplemented.

## Foundation gate (2026-12-28)

The owner authorized correction of the audit defects before MSR-008. Full law definitions, typed predicates, effective switches, review confirmations, trusted recompilation and immutable specification/review persistence are now validated. See [MSR-007-HARDENING](tickets/MSR-007-HARDENING.md) and [verification](reports/msr-007-hardening.md): 102 passing tests at that gate. Prior compiled artifacts require recompilation and review; existing database data was not migrated.

## MSR-008 (2026-12-28)

Host-bound staged resolution now verifies the active world/branch/revision/constitution, typed action inputs, capabilities, applicable executable laws, and declared component effects. The stored snapshot remains unchanged. See [gateway contract](GATEWAY.md) and [verification](reports/msr-008-gateway.md): 147 passing tests. Action commits, resource ledger, clock drivers, and live simulation remain unimplemented.
