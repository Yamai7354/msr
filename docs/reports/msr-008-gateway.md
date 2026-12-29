# MSR-008 verification report

**Date:** 2026-12-28  
**Ticket:** [MSR-008](../tickets/MSR-008.md)  
**Result:** verified staged action gateway. MSR-009 not started.

## Evidence

| Acceptance | Regression evidence |
|---|---|
| Forged/inappropriate grant, unauthorized actor, action, scope or target rejected | `test_action_admission_and_redaction`, `test_separate_typed_host_grant_and_author_role_required`, `test_unknown_target_even_with_host_grant` |
| Stale revision and constitution | `test_action_admission_and_redaction` |
| Missing handler or evaluator, changed manifest, unknown mechanic rejected | `test_missing_handler_and_evaluator_fail_closed`, `test_manifest_changed_under_same_version_rejected`, `test_unknown_mechanic_even_with_host_grant` |
| World/entity/region/property matching, missing law, disabled and conditional capabilities | `test_scoped_rule_matches_participants`, `test_no_applicable_law_is_not_permissive`, `test_disabled_capability_never_calls_resolver`, `test_conditional_capability_requires_true_predicate` |
| Dependency order, explicit gameplay override, hard-constraint preservation | `test_law_dependency_order_precedes_specificity_order`, `test_explicit_narrow_gameplay_override_can_replace_broader_gameplay_policy`, `test_hard_constraints_survive_explicit_gameplay_override` |
| Typed inputs, forbidden writes, duplicate writes, value types, numeric bounds, unauthorized entity references | `test_action_admission_and_redaction`, `test_forbidden_and_invalid_effect_plans`, `test_declared_numeric_bounds_checked_on_staged_writes`, `test_bootstrap_rejects_out_of_bounds_component`, `test_entity_reference_effect_must_be_in_authorized_targets` |
| Generic public denial; private trace retains reason | `test_action_admission_and_redaction`, `test_non_plan_result_and_explicit_resolver_denial` |
| Snapshot unchanged, deterministic local RNG, text intent not executed, unexpected exceptions fail fast | `test_staging_is_repeatable_and_never_commits`, `test_resolver_cannot_modify_isolated_canonical_snapshot`, `test_rng_repeatable_and_intent_is_not_mechanic_input`, `test_unexpected_resolver_bug_raises_without_effects` |

The 45 added test cases use trusted test doubles, not implemented gameplay/resource packs. Successful and rejected stages do not write canonical state or time. Private trace examples: `host_scope_valid -> snapshot_version_valid -> law_matched -> law_passed -> staged_effects_valid`; a physical predicate violation yields `law_denied -> law_rejected` with only a generic rejection in the public projection.

## Commands (existing isolated project venv)

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
.\.venv\Scripts\ruff.exe check --no-cache .
.\.venv\Scripts\ruff.exe format --check --no-cache .
.\.venv\Scripts\msr.exe --help
.\.venv\Scripts\msr.exe status
```

- 147 passed (102 previous plus 45 added).
- Ruff lint passed; 112 files formatted.
- CLI confirms staged action gateway available, atomic action commits not implemented.
- Existing venv used; no package sync, model/network calls, sibling modifications, or Git commits.

## Decisions and unresolved work

- Strict action parameter schema and optional integer field bounds are part of compiled metadata. Previously compiled/approved artifacts need recompilation and review; none were migrated. Package stays at working-tree version 0.6.0, not a new packaged release.
- Predicate truth is evaluated by pinned trusted code, not interpreted from prose. `prohibit` true rejects, `condition`/`permit` false rejects. Physical hard constraints remain effective even with a narrower gameplay override. Only explicitly declared and proven narrower gameplay-policy overrides are supported at this stage.
- Only staged component field writes are implemented. Resource conservation, ownership/location/lifecycle changes, commit-time checks, causal references, receipt/event/outbox/schedule persistence, active nondeterministic recording, and shadow execution are intentionally deferred. `staged` is not committed and does not authorize a later caller to write blindly. MSR-009 must validate inside its transaction.
- Trusted code is not sandboxed from Python side effects; handlers get copies and no store handle. Host issuance/authenticity and pure bounded mechanics remain explicit trust boundaries.

See [gateway contract](../GATEWAY.md). Next: MSR-009, pending owner authorization. Approved architecture preserved.
