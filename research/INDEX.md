# MSR research register

This register organizes evidence and open questions. It does not authorize experiments, ablations, or sibling measurements. Build and verify the reference runtime before research switches.

## Preserved evidence

| Item | Location | Status |
|---|---|---|
| Source audit, 2026-12-27 | [docs/audit.md](../docs/audit.md) | Read-only inspection notes; not a new measurement |
| Architecture, revision 0.2 | [docs/architecture.md](../docs/architecture.md) | Approved 2026-12-28 |
| Implementation backlog | [docs/tickets.md](../docs/tickets.md) | Planned; simulation work not started |

## Open decisions

These remain review items from the architecture proposal:

- Confirm name/path `MSR`, local Python + SQLite, and discrete symbolic time for V1
- Choose the first pack list, integer logical unit, and quantum per compiled profile
- Decide later whether a neutral host-side content service is warranted
- Keep NOESIS migration out of scope
- Leave shared versus private creator-world privacy policy at the consumer level

## Rules

- Record new findings here or in a dated note; do not silently rewrite `docs/architecture.md`
- Keep observed behavior separate from proposals
- Do not start live inference, sibling adapters, or ablation studies during setup
- Future experiments need a pre-registered question, isolated fixtures, and owner approval after the reference runtime exists

## Notes

No MSR experiments have been run in this repository.
