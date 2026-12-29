# MSR-005 verification report

**Date:** 2026-12-28  
**Ticket:** [MSR-005](../tickets/MSR-005.md)  
**Result:** Constitution compiler published. Coverage reports and world bootstrap are not implemented.

## Commands and results

```powershell
uv sync --python 3.12
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
```

| Command | Result |
|---|---|
| `uv run pytest -q` | 51 passed |
| `uv run ruff check .` | All checks passed |
| `uv run ruff format --check .` | 89 files already formatted |

## Acceptance evidence

| Criterion | Evidence |
|---|---|
| Reordered identical input has same canonical digest | `test_reordered_input_keeps_canonical_digest` |
| Missing dependency | `test_missing_law_dependency_is_diagnosed` |
| Cyclic rules | `test_cyclic_rules_are_diagnosed` |
| Unresolved required decision | `test_unresolved_required_decision_is_diagnosed` |
| Conflicting selectors | `test_conflicting_selectors_are_diagnosed` |
| Unsupported capability | `test_unsupported_capability_is_diagnosed` |
| Explicit lawful scoped override succeeds | `test_lawful_scoped_override_succeeds` |

## Not done

- MSR-006 coverage report, draft/review hash, and bootstrap plan
- Store, gateway, clocks, and gameplay packs
- Sibling adapters and live inference

## Next

MSR-006.
