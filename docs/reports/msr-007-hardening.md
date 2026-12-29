# Foundation hardening verification

Date: 2026-12-28  
Ticket: [MSR-007-HARDENING](../tickets/MSR-007-HARDENING.md)  
Result: verified; MSR-008 has not started.

## Evidence

| Audit problem | Correction | Regression evidence |
|---|---|---|
| Compiled laws lost predicates, parameters and classification | `CompiledRule` retains the full `LawDefinition`; mechanic fingerprints retain the definition and declared writes | `test_complete_compiled_law_is_retained` |
| Unknown capabilities, arbitrary conditions, invalid predicates, no covering law, duplicate declarations, selected exclusions | Compiler rejects these with typed diagnostics; conditional capability names a declared matching conditional law | `test_invalid_constitutions_block`, `test_supported_conditional_capability_references_typed_law` |
| Duplicate mechanic last-write-wins | Registry rejects duplicate identifiers before compiling | `test_duplicate_mechanic_not_last_write_wins` |
| Wrong-scope, unknown and shadow switches | Scope and completeness checked; effective config retained in compiled artifact; inactive pack allowed only when its capabilities are disabled and active dependents do not require it | `test_switch_scope_and_canonical_availability`, `test_explicit_switch_config_is_preserved`, `test_inactive_pack_remains_pinned_when_constitution_disables_its_capability` |
| Excluded law still present, unknown mandatory mechanics, stale review | Decision coverage checks selected capability/law identity; both exact hashes required | `test_coverage_reconciles_decisions`, `test_stale_review_confirmation_rejected`, `test_excluded_disabled_capability_is_not_confused_with_installed_mechanic` |
| Forged compiled content and forged bootstrap record | Compute constitution content hash from complete compiled artifact; recompile spec and decisions against trusted registry and match full plan | `test_validated_tampered_constitution_rejected`, `test_rehashed_tamper_rejected_by_trusted_recompile`, `test_tampered_plan_rejected` |
| Missing original spec and review record | Persist complete specification and bootstrap plan alongside constitution; recover and check hash/identity on restart | `test_restart_recovers_spec_constitution_review` |
| Unknown component references / duplicated and unknown entity schemas | Typed entity reference field, schema checks, declaration uniqueness | `test_unknown_component_entity_reference_rejected`, `test_invalid_constitutions_block` |
| Mid-transaction write failure | All eight tables roll back; subsequent retry works | `test_late_fault_rolls_back_all_eight_tables_and_retry_succeeds` |
| Position-based visibility hash ambiguity | Array ordering retained if visibility pointers use array positions | `test_indexed_visibility_changes_spec_identity_if_laws_reordered` |

## Commands (project venv, no network)

```powershell
$env:PYTHONDONTWRITEBYTECODE='1'
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
.\.venv\Scripts\ruff.exe check --no-cache .
.\.venv\Scripts\ruff.exe format --check --no-cache .
.\.venv\Scripts\msr.exe --help
.\.venv\Scripts\msr.exe status
```

- 102 passed (66 original plus 36 regression cases).
- Lint passed; 106 files formatted.
- CLI reports compiler, coverage and canonical store available; action gateway is not implemented.
- No dependency sync was required; existing project environment used. No external requests, model calls, or sibling changes.

## Decisions and limitations

- The consumer API now requires `plan_bootstrap(report, constitution_hash, review_hash)` and `store.bootstrap(spec, compiled, plan, registry=trusted_registry)`. Confirmations must come from the trusted host; hashes are content checks, not author authentication or signatures. The store independently recompiles instead of trusting a hash field on a model.
- The pack manifest declares predicate and parameter types explicitly. `CapabilityDeclaration.condition` denotes a law ID, not prose. `entity_ref` denotes a local entity ID in a typed component. General predicate execution, component effect bounds and write enforcement remain future gateway/pack work.
- If no switch config is supplied, compilation constructs and records the deterministic reference configuration; unsupported default mode blocks. If supplied, every selected pack requires a scoped mode. Switch config remains distinct from law permissions, but is included in the compiled activation artifact digest. Runtime shadow evaluation, mode changes, clocks, and replay are not implemented here.
- Revision 0.2 remains unchanged. The tightened prototype artifact shape and digest are incompatible with pre-hardening compiled/approval records; they must be recompiled and reviewed. Legacy persisted worlds missing the new specification/review rows fail reads; no migration, deletion or modification of existing world data was attempted.
- The example resource pack is still a fixture, not a simulation mechanism. General reference/pointer semantics, complete module manifest configuration metadata, canonical action effects and resource conservation execution remain planned. No claim of a finished simulation runtime.
- No Git commits exist; no commit was created. Review the working tree before committing.

## Gate outcome

The audited admission/approval defects are covered by passing regression probes. Continue at MSR-008 only when the owner authorizes the next ticket. Preserve the original design bundle and all earlier evidence.
