# MSR-003 verification report

**Date:** 2026-12-28  
**Ticket:** [MSR-003](../tickets/MSR-003.md)  
**Result:** Protocol defined and tested. Simulation mechanisms remain unimplemented.

## Commands and results

```powershell
uv sync --python 3.12
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
```

| Command | Result |
|---|---|
| `uv run pytest -q` | 33 passed |
| `uv run ruff check .` | All checks passed |
| `uv run ruff format --check .` | Clean after format |

## Acceptance evidence

| Criterion | Evidence |
|---|---|
| Cross-process digest stable | `test_digest_stable_across_processes` |
| Invalid units rejected | `test_invalid_units_are_rejected` |
| Duplicate identities rejected | `test_duplicate_identities_are_rejected` |
| Missing references rejected | `test_missing_references_are_rejected` |
| disabled/shadow/deterministic/active validated | `test_supported_switch_modes_validate` |
| Missing dependency blocked | `test_missing_dependency_and_incompatibility_are_blocked` |
| Incompatible switches blocked | same test |
| Non-disableable invariants enforced | `test_core_invariants_cannot_be_disabled` |

## Not done

- MSR-004 pack registry and handlers
- Compiler, store, gateway, scheduler drivers
- Sibling adapters and live inference

## Next

MSR-004.
