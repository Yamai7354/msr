# MSR canonical store

**Ticket:** MSR-007, with foundation corrections in MSR-007-HARDENING  
**Status:** Defined. Bootstrap writes canonical state. The staged gateway reads it and does not commit actions.

## Interface

`CanonicalStore` is the storage interface. `SqliteStore` is the local reference backend. Worlds are keyed by `world_id` and `branch_id`, so two worlds may reuse the same local entity IDs.

```mermaid
flowchart TD
  Plan[Hash-confirmed BootstrapPlan] --> Admit[Recompile and compare approval]
  Spec[EnvironmentSpec] --> Admit
  Compiled[CompiledEnvironment] --> Admit
  Registry[Trusted PackRegistry] --> Admit
  Admit -->|valid| Tx[Single SQLite transaction]
  Admit -->|invalid| Reject[No world row]
  Tx --> Worlds[worlds, constitutions, specifications, plans]
  Tx --> State[entities, components, resources, relations]
```

## Immutable versions

Bootstrap writes the compiled constitution under `(world_id, constitution_digest)` and the world row under `(world_id, branch_id)`. A second bootstrap of the same world and branch is rejected. Constitution rows are not overwritten.

## Atomic bootstrap

Bootstrap validates the environment specification, compiled constitution, and hash-confirmed plan, then writes worlds, constitutions, entities, components, resources, and relations in one SQLite transaction. Invalid references, negative quantity ranges, unknown component fields, and containment cycles fail before commit. A failed bootstrap leaves no world row.

## Restart

Closing and reopening the same SQLite file preserves canonical entities, resources, relations, revision, and constitution digest.

The staged gateway may read a snapshot. Receipts, action commits, and resource transfers remain later tickets.

## Foundation gate

`bootstrap(spec, compiled, plan, registry=trusted_registry)` independently recompiles the environment and reviewed decisions, recomputes content hashes and compares the complete approval record. It persists the complete specification and bootstrap plan in two additional immutable tables in the same transaction. Readers expose `get_specification`, `get_constitution`, and `get_bootstrap_plan`; legacy worlds lacking these records fail closed. Typed entity reference fields must resolve in the world. No migration of previous prototype data was attempted. See [verification](reports/msr-007-hardening.md).
