# MSR coverage and bootstrap plan

**Ticket:** MSR-006  
**Status:** Defined. A bootstrap plan is the approval record. Persistence happens in the store.

## Draft decisions

Consumers submit typed `DraftDecision` records: key, status, kind, value, origin, integer confidence, and edited revision. Statuses are `explicit`, `inherited`, `delegated`, `excluded`, `unresolved`, and `discoverable`. Genre text is recorded as text. It does not select packs or imply fantasy mechanics.

```mermaid
flowchart TD
  Decisions[DraftDecision records] --> Cover[coverage_report]
  Spec[EnvironmentSpec] --> Cover
  Cover -->|genre text| Record[Recorded labels only]
  Cover -->|excluded rules| Handled[Recorded exclusions]
  Cover -->|delegated or unknown mandatory| Block[Activation blocked]
  Cover -->|optional descriptive unknown| Warn[Reported, not blocking]
  Cover -->|success| Review[Constitution digest and review hash]
```

## Coverage

The coverage report compiles the environment, then classifies decisions:

- Intentionally excluded rules are recorded and do not become unresolved gaps.
- Delegated or unknown mandatory mechanics block activation.
- Optional descriptive unknowns are reported and do not block.
- The consumer-facing API has no LLM dependency.

## Review hash and bootstrap plan

A successful report includes a review contract: specification hash, constitution digest, draft hash, and review hash. `plan_bootstrap(report, confirmed_hash, confirmed_review_hash)` requires both exact compiled constitution and reviewed-draft hashes from the host. Any mismatch is rejected. The plan names the environment, hashes, and pinned packs. Canonical persistence is described in [STORE.md](STORE.md).

Mandatory decision keys must identify an available compiled capability. Exclusions must agree with actual law/capability selection. An excluded capability may have an installed, inactive mechanic. The bootstrap plan preserves reviewed decisions for independent recompilation at storage admission.
