# MSR-007 verification report

**Date:** 2026-12-28  
**Ticket:** [MSR-007](../tickets/MSR-007.md)  
**Result:** SQLite store and atomic bootstrap published. The action gateway is not implemented.

## Commands and results

```powershell
uv sync --python 3.12
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
```

| Command | Result |
|---|---|
| `uv run pytest -q` | 66 passed |
| `uv run ruff check .` | All checks passed |
| `uv run ruff format --check .` | 103 files already formatted |

## Acceptance evidence

| Criterion | Evidence |
|---|---|
| Two worlds with same local IDs remain isolated | `test_two_worlds_with_same_local_ids_remain_isolated` |
| Invalid references fail atomic bootstrap | `test_invalid_reference_fails_atomic_bootstrap` |
| Invalid ranges fail atomic bootstrap | `test_invalid_range_fails_atomic_bootstrap` |
| Containment cycles fail atomic bootstrap | `test_containment_cycle_fails_atomic_bootstrap` |
| Restart preserves canonical state | `test_restart_preserves_canonical_state` |

## Not done

- MSR-008 action gateway
- Receipt commit, resource ledger, clocks, and gameplay packs
- Sibling adapters and live inference

## Next

MSR-008.
