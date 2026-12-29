# MSR-007-HARDENING - Foundation integrity gate

- Status: Done (owner-authorized correction after MSR-007)
- Scope: MSR-002 through MSR-007; setup remains intact
- Dependencies: MSR-007
- Next: MSR-008, not implemented by this ticket
- Authority: [approved architecture](../architecture.md), [charter](../PROJECT_CHARTER.md)

## Acceptance

- [x] Preserve complete compiled law definitions and typed mechanic metadata; reject duplicate mechanics, unsupported or ill-typed declarations, contradictory exclusions, and duplicate identities.
- [x] Validate scoped switches; preserve effective configuration; inactive packs cannot supply mandatory enabled mechanics.
- [x] Reconcile mandatory/excluded draft decisions with actual compiled capabilities/rules; require both exact approval hashes.
- [x] Recompute compiled content hash and independently recompile against trusted registry before any bootstrap write; reject forged or stale artifacts.
- [x] Persist and recover complete immutable specification, compiled constitution, and bootstrap approval; validate typed component references and reject unknown/duplicate schemas.
- [x] Demonstrate rollback after a late write failure across all eight tables; preserve restart and world isolation behavior.
- [x] Regression tests for both audits; local checks only; no sibling edits, inference, or gateway implementation.

## Evidence

[Foundation hardening report](../reports/msr-007-hardening.md), `tests/test_foundation_hardening.py`. Original 66 tests retained; 36 new cases, 102 passed. No architecture revision was changed.
