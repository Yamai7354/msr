# System Map

## Responsibility

MSR owns artificial environmental causality. Hosts and agents submit trusted requests. MSR decides legal effects. Durable commit of those effects is not implemented yet.

## Components

| Component | Intended responsibility | Current state |
|---|---|---|
| Package and CLI | Installable `msr` entry | Package 0.6.0; CLI reports status only |
| Contract schemas | Strict environment, law, action, receipt, and observation records | MSR-002 published |
| Protocol rules | Time, digest, identity, RNG, units, switches, invariants | MSR-003 published |
| Pack registry | Trusted manifests, versions, typed writes, and handlers | MSR-004 published |
| Constitution compiler | Validate packs, laws, and capabilities before a world exists | MSR-005 published |
| Coverage and bootstrap plan | Report gaps and confirm the compiled hash | MSR-006 published |
| Canonical store | Durable world, branch, entity, and constitution state | MSR-007 published |
| Action gateway | Authorize, resolve, and commit or reject | MSR-008: authorize and stage only |
| Scheduler and clocks | Manual, stepped, and recorded real-time advancement | Not implemented |
| Observation projection | Scoped evidence for authorized observers | Not implemented |
| Sibling adapters | Optional MAR, KGK, MAP, and MCR bridges | Deferred |

## Flow

Intended flow: a consumer drafts an environment specification; the compiler accepts or rejects it; a host submits a trusted action; the gateway commits or rejects; observers receive scoped evidence.

Current flow: compile a constitution, confirm both review hashes, bootstrap a world into SQLite, then stage a trusted action without writing effects.

```mermaid
flowchart LR
  Spec[EnvironmentSpec] --> Compile[Compiler]
  Packs[PackRegistry] --> Compile
  Compile --> Cover[Coverage]
  Cover --> Store[SQLite bootstrap]
  Store --> Gate[ActionGateway.stage]
  Grant[HostGrant] --> Gate
  Gate --> Public[Redacted public view]
  Gate -.-> Commit[MSR-009 commit]
```

See [DIAGRAMS.md](DIAGRAMS.md) for the full current-state set.

## State and authority

Canonical world state lives in this repository's SQLite store. Staging reads that state and returns a host-only plan. Sibling databases remain outside MSR.

## External boundaries

MSR core must run without sibling packages. Optional adapters, if later approved, would live outside core and stay version-pinned.

## Intended and current topology

Intended: standalone runtime, optional adapters later.  
Current: contracts, protocol, packs, compiler, coverage, store, and staged gateway. No sibling connections. No action commits.
