# MSR-SETUP-006 — Isolated testing environment

- Status: Done
- Depends on: MSR-SETUP-002
- Specification: [Setup index](README.md), [MSR-001](../MSR-001.md)

## Deliverable

A project-local virtualenv and pytest suite that can install and import `msr` without sibling packages.

## Acceptance

- [x] Isolated install succeeds with Python 3.12
- [x] Importing `msr` does not load MAR, KGK, MCR, MAP, or NOESIS
- [x] Bootstrap tests pass in the isolated environment
- [x] No live inference or network services are required

## Evidence

`uv run pytest -q` → 6 passed. Fresh venv install listed only the `msr` distribution. See [setup verification](../../reports/setup-verification.md).
