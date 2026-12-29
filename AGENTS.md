# MSR agent rules

Standalone Modular Simulation Runtime at `E:\ai\msr`. Architecture revision 0.2 is approved. Current code has contracts, protocol rules, packs, a constitution compiler, coverage reports, bootstrap plans, and a canonical SQLite store. The staged action gateway is available; atomic commits are not implemented.

## Read first

1. `docs/INDEX.md`
2. `docs/PROJECT_CHARTER.md`
3. `docs/PROJECT_STATUS.md`
4. `docs/DIAGRAMS.md`
5. The current ticket under `docs/tickets/`

## Commands

```powershell
uv sync --python 3.12
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run msr --help
uv run msr status
```

Use the project `.venv`. Do not install MSR into a sibling project's environment.

## Authority

- Destination: `docs/PROJECT_CHARTER.md`
- Current reality: `docs/PROJECT_STATUS.md`
- Approved architecture: `docs/architecture.md`
- Ownership: `docs/OWNERSHIP.md`
- Contract examples: `examples/contracts/`
- Route: `docs/tickets.md` and `docs/tickets/`
- Setup stop: `docs/reports/setup-verification.md`

If the approved architecture and current code disagree, the code is current reality and the unimplemented parts remain planned work.

## Rules

- Implement only the authorized ticket. MSR-009 is next after MSR-008.
- Do not implement atomic commits, resource ledger, scheduler, or clocks until those tickets are in scope.
- Do not import or depend on MAR, KGK, MCR, MAP, CRS, Echo, or NOESIS.
- Do not modify sibling projects, their data, or their configs.
- Do not copy `.env` files or credentials into this repository.
- Do not make live model or network calls.
- Fail closed. Unknown is not allowed. Do not add silent fallbacks.
- Do not treat prose as an executable law.
- Keep NOESIS integration out of scope.

## Protected areas

- `docs/architecture.md`, `docs/audit.md`, `docs/tickets.md`, and `docs/tickets/MSR-*.md` are the preserved design bundle. Update ticket status and evidence; do not silently rewrite the proposal.
- `research/` records questions and evidence. It does not authorize experiments before the reference runtime exists.
