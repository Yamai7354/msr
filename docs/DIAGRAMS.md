# MSR diagrams

These diagrams describe the **current** standalone runtime. The approved proposal diagrams remain in [architecture.md](architecture.md). Atomic action commits, receipts, clocks, and observations are still planned.

## Current runtime flow

```mermaid
flowchart TD
  Host[Host or consumer] --> Spec[EnvironmentSpec and DraftDecision records]
  Spec --> Compile[compile_constitution]
  Packs[Trusted PackRegistry] --> Compile
  Compile -->|diagnostics| Host
  Compile -->|CompiledEnvironment| Cover[coverage_report]
  Cover -->|blocked| Host
  Cover -->|review hashes| Plan[plan_bootstrap]
  Plan --> Store[SqliteStore.bootstrap]
  Packs --> Store
  Store --> World[Canonical world snapshot]
  Host --> Grant[HostGrant issued separately]
  Actor[Actor or agent proposal] --> Request[ActionRequest]
  Request --> Gate[ActionGateway.stage]
  Grant --> Gate
  World --> Gate
  Packs --> Gate
  Gate -->|rejected, stale, or unsupported| Public[public_view]
  Gate -->|staged EffectPlan| HostOnly[Host-only StagedAction]
```

## Compile, review, and bootstrap

```mermaid
sequenceDiagram
  participant Host
  participant Compiler
  participant Coverage
  participant Store
  Host->>Compiler: EnvironmentSpec plus trusted packs
  Compiler-->>Host: CompiledEnvironment or typed diagnostics
  Host->>Coverage: compiled result plus draft decisions
  Coverage-->>Host: constitution digest and review hash
  Host->>Store: spec, compiled artifact, confirmed hashes, registry
  Store->>Compiler: independent recompile
  Store-->>Host: WorldSnapshot at revision 0
```

## Store isolation

```mermaid
flowchart LR
  DB[(SQLite file)]
  DB --> Alpha[world.alpha / branch.main]
  DB --> Beta[world.beta / branch.main]
  Alpha --> A1[ent.actor.a]
  Beta --> B1[ent.actor.a]
  Alpha --> C1[constitution digest]
  Beta --> C2[constitution digest]
```

Two worlds may reuse the same local entity IDs. Reads always name `world_id` and `branch_id`.

## Staged action path

```mermaid
flowchart TD
  Req[ActionRequest] --> Parse[Parse request and reject forged grant fields]
  Grant[Separate HostGrant] --> Scope[World, branch, actor, and target scope]
  Parse --> Scope
  Scope --> Snap[Load snapshot and check revision plus constitution]
  Snap --> Laws[Match applicability index and evaluate trusted predicates]
  Laws --> Resolve[Trusted handler on isolated context]
  Resolve --> Writes[Declared component writes only]
  Writes --> Stage[StagedAction bound to snapshot hash]
  Stage --> Private[Private host trace]
  Stage --> Public[Redacted public_view]
```

A `staged` result is not a receipt and does not change canonical state. MSR-009 must re-validate inside a write transaction.

## Package map

```mermaid
flowchart TB
  CLI[msr CLI] --> Contracts[msr.contracts]
  Compiler[msr.compiler] --> Contracts
  Compiler --> Packs[msr.packs]
  Compiler --> Protocol[msr.protocol]
  Store[msr.store] --> Compiler
  Store --> Protocol
  Gateway[msr.gateway] --> Store
  Gateway --> Packs
  Gateway --> Contracts
```

## Implemented versus planned

```mermaid
flowchart LR
  Done[Implemented] --> C[Contracts]
  Done --> P[Protocol]
  Done --> K[Pack registry]
  Done --> M[Compiler and coverage]
  Done --> S[SQLite bootstrap]
  Done --> G[Staged gateway]
  Next[Planned] --> Commit[MSR-009 atomic commit]
  Next --> Ledger[MSR-010 resource ledger]
  Next --> Clock[MSR-011 to MSR-014 scheduler and replay]
```
