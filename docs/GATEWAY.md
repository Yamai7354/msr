# MSR staged action gateway

**Ticket:** MSR-008. **Status:** staged resolution available; no action commits.

```mermaid
sequenceDiagram
  participant Host
  participant Gateway
  participant Store
  participant Handler
  Host->>Gateway: ActionRequest plus separate HostGrant
  Gateway->>Store: Read world snapshot
  Gateway->>Gateway: Check revision, constitution, laws, capabilities
  Gateway->>Handler: Isolated ResolutionContext
  Handler-->>Gateway: EffectPlan of declared writes
  Gateway-->>Host: StagedAction or redacted denial
  Note over Store: Snapshot unchanged
```

## Trusted host boundary

`ActionGateway(store, registry).stage(payload, grant=host_grant)` returns a host-only `ActionStageResult`. The action may be an untrusted mapping or typed request. The host must supply a separately issued typed `HostGrant`; request-supplied authority is never honored. Author grants do not perform actor actions. The actor, requested action and targets must be within the exact world/branch grant, and the actor must be an active instance. Grant authenticity is the host's responsibility; this module is not a public authentication service.

The gateway verifies expected revision and constitution against the store before any handler invocation. It reconciles pinned mechanic metadata with trusted recompilation, checks required capabilities, verifies declared action parameter names/types, and rejects unresolved references. A handler receives an isolated `ResolutionContext`, not a store or a grant. Free-text intent is intentionally omitted from execution input. Resource targets are recognized as identities; resource effects are not implemented yet.

## Applicability and rule semantics

- Candidate rules are taken from the compiled applicability index for the action. World scope is universal; entity scope matches actor/target participants; region scope uses containment ancestry; property scope matches component schema. Resource owners participate in scope checks but do not acquire write permission.
- Dependencies precede dependent rules; unavailable dependencies fail closed. No matching law means unsupported, not allowed.
- A registered `evaluate_rule(context, law)` is a trusted predicate evaluator returning an exact boolean. Empty predicate maps are unconditional. Predicate true triggers a `prohibit`; `permit` and `condition` require true. An applicable unavailable-mechanic law with matching predicate produces unsupported. Ambiguous multi-effect laws fail closed until composition semantics exist.
- An explicit more-specific gameplay override may replace a broader gameplay policy only with proven scope containment covering the relevant participants. Physical hard constraints still apply. This conservative boundary prevents a scoped gameplay override from waiving a physical invariant.
- Conditional capabilities must reference an applicable condition law; disabled capabilities reject explicitly. Only deterministic mode is supported for staging; active nondeterministic input recording and shadow execution remain future work.
- The `register_handler(id, version, resolver, evaluate_rule=checker)` API keeps legacy callable registration for compiler fixtures. For an action with predicates, a missing checker is unsupported. Unexpected trusted-code programming errors propagate; expected `ContractError` denials are traced privately.

## Effect plan and safety

`EffectPlan` currently permits only typed writes to fields of existing component instances. The effect resolver runs only after applicable checks pass. Every write must be declared by the pinned mechanic, address the bound actor or an explicitly authorized entity target, match the existing schema/type and integer min/max bounds, and avoid duplicate write addresses. Entity-reference values must be live, scoped and authorized. Field bounds are also checked at bootstrap. No entity creation, resource mutation, ownership/location transfer, scheduling, or event/receipt commit is available in this ticket. A component write does not imply a full ownership/location transition.

`ResolutionContext.rng_stream(name)` derives a local deterministic stream from the environment seed, world, branch, revision, constitution, typed action inputs and handler version. It leaves canonical RNG state untouched. Trusted handlers must be pure and bounded; a deep copy prevents accidental mutation of the gateway snapshot, not deliberate arbitrary Python side effects by a trusted extension.

The returned `StagedAction` binds the request digest, caller, active constitution, pre-revision, snapshot hash, selected laws, and validated plan. `staged` means validated for that snapshot only, never committed, and is not a receipt. MSR-009 must independently check/re-stage within the write transaction, not trust a consumer-supplied staged result.

## Visibility

The private host trace records selected rules, decisions, and detailed denial codes. Only `result.public_view()` should be sent to an actor/client: it includes a generic status and reason, with no law identities, hidden predicate values, trace text or staged private effects. Full observation projections remain later work. Unexpected exceptions are host errors, not client responses.

## Deferred

Durable receipts, idempotent retries, commit-time concurrency, events, outbox, scheduled work, resource ledger, causality-reference lookup, clock drivers, replay, real mechanic packs and external adapters. Nonempty causal references are rejected as unsupported until canonical event lookup is implemented. See [MSR-008 verification](reports/msr-008-gateway.md).
