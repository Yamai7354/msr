# MSR-002 verification report

**Date:** 2026-12-28  
**Ticket:** [MSR-002](../tickets/MSR-002.md)  
**Result:** Contracts and ownership matrix published. Simulation mechanisms remain unimplemented.

## Scope

MSR-002 finalized the ownership matrix and versioned typed contracts for `EnvironmentSpec`, `LawDefinition`, `EntityRecord`, `ActionRequest`, `HostGrant`, `ActionReceipt`, `WorldEvent`, and `ObservationEnvelope`. Schema examples are in `examples/contracts/`.

This ticket did not implement the constitution compiler, SQLite store, action gateway, clocks, or packs.

## Environment

| Item | Value |
|---|---|
| Python | 3.12.11 |
| Package | `msr==0.1.0` |
| Runtime dependency | `pydantic==2.14.4` |
| Schema version | `1.0.0` |

## Commands and results

```powershell
uv sync --python 3.12
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run msr status
```

| Command | Result |
|---|---|
| `uv sync --python 3.12` | Installed `msr` 0.1.0 and Pydantic 2.14.4 |
| `uv run pytest -q` | 21 passed |
| `uv run ruff check .` | All checks passed |
| `uv run ruff format --check .` | 64 files already formatted |
| `uv run msr status` | Reports typed contracts available; simulation runtime is not implemented |

## Acceptance evidence

| Criterion | Evidence |
|---|---|
| Unknown fields denied | `test_unknown_fields_are_denied` |
| Missing IDs denied | `test_missing_ids_are_denied` |
| Invalid rates denied | `test_invalid_rates_are_denied` |
| Malformed pointers denied | `test_malformed_pointers_are_denied` |
| Self-forged host grant denied | `test_self_forged_host_grant_is_denied` |
| JSON round trip exact | `test_example_round_trip_exact` for all eight published examples |

## Decisions

- Contracts use Pydantic strict models with `extra="forbid"`.
- Host grants are parsed only as a separate object. Action payloads that include grant fields are rejected.
- Rates are positive integer ratios.
- Pointers must be RFC 6901 JSON Pointers.
- Logical unit and quantum are required per environment spec. No universal minute was chosen.

## Not done

- MSR-003 time, serialization digest, RNG, and feature-switch protocol
- Compiler, store, gateway, scheduler, packs
- Sibling adapters
- Live inference

## Stop

MSR-002 is complete. MSR-003 is the next ticket.
