# MSR protocol

**Ticket:** MSR-003  
**Status:** Defined. These rules are used by compilation, bootstrap, and staging. Clocks and replay are not implemented.

## Logical time

Time is discrete and symbolic. Each environment declares a supported unit and a positive integer quantum. V1 supports the time unit `tick`. Instants must be nonnegative and aligned to the quantum. Time does not move backwards. Wall-clock timestamps are audit metadata only and never form identity.

```mermaid
flowchart LR
  Unit[logical_time_unit tick] --> Instant[Nonnegative aligned instant]
  Instant --> Advance[Explicit advance by quantum]
  Advance --> Later[Later instant]
  Wall[Wall clock] -.-> Audit[Audit metadata only]
```

## Canonical serialization

Canonical bytes are UTF-8 JSON with sorted keys, compact separators, and no floats or NaN. The digest is SHA-256 of those bytes. The same payload must produce the same digest in another process.

## Deterministic identity and RNG

Internal IDs are derived from kind, world, branch, causal ID, logical sequence, handler ID, and handler version. Named RNG streams are counter-mode SHA-256 keyed by environment seed and stream name. Outputs are unsigned 64-bit integers.

## Units

Supported quantity units: `unit.item`, `unit.claim`, `unit.resource`. Unknown units are rejected.

## Identity and references

Within one environment specification, entity, law, resource, relation, and pack identities must be unique. Containment, ownership, resource owners, and relation ends must refer to an entity in the same world.

## Feature switches

Module manifests declare supported modes: `disabled`, `shadow`, `deterministic`, `active`. A host-owned switch config selects one mode per module. Missing manifests, unsupported modes, missing dependencies, and incompatible enabled modules are blocked.

## Non-disableable invariants

These cannot be switched off: identity, authority, causality, commit gate, receipt integrity, isolation.

## Foundation gate clarifications

Unknown disabled invariant names are rejected. Canonical map keys must be strings. Entity type schema versions and component identities are unique. Pack switch settings are scoped to the initial world and branch, complete for selected packs, and recorded in the compiled artifact. Disabled/shadow packs cannot satisfy canonically enabled capabilities. See [verification](reports/msr-007-hardening.md).
