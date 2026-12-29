# MSR setup verification report

**Date:** 2026-12-28  
**Repository:** `E:\ai\msr`  
**Result:** Setup complete. Stop here. Architecture approval is required before MSR-002.

## Scope

This pass established the standalone repository, package bootstrap, engineering rules, documentation, research register, and isolated test environment. It preserved the architecture proposal, source audit, and MSR-001 through MSR-023 backlog. It did not implement simulation mechanisms.

The requested setup index was not present when work resumed. Setup tickets were written from the owner's setup request, MSR-001, and the backlog execution rules, then executed in dependency order.

## Environment

| Item | Value |
|---|---|
| OS | Windows |
| Python | 3.12.11 via `uv` |
| uv | 0.13.5 |
| Package | `msr==0.0.0` |
| Runtime dependencies | none |
| Dev tools | `pytest==9.2.0`, `ruff==0.17.8` |
| Git | initialized on `master`, no commits |

## Commands and results

Project environment:

```powershell
uv sync --python 3.12
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run msr --help
uv run msr --version
uv run msr status
```

| Command | Result |
|---|---|
| `uv sync --python 3.12` | Created `.venv`; installed `msr` plus pytest/ruff |
| `uv run pytest -q` | 6 passed |
| `uv run ruff check .` | All checks passed |
| `uv run ruff format --check .` | 46 files already formatted |
| `uv run msr --help` | Exit 0 |
| `uv run msr --version` | `msr 0.0.0`, exit 0 |
| `uv run msr status` | Reports simulation runtime is not implemented, exit 0 |

Fresh isolated install, no sibling packages:

```powershell
uv venv --python 3.12 E:\ai\msr\.tmp\iso-venv
uv pip install --python E:\ai\msr\.tmp\iso-venv\Scripts\python.exe E:\ai\msr
E:\ai\msr\.tmp\iso-venv\Scripts\python.exe -c "import msr, importlib.metadata as m; print(msr.__file__); print(sorted({d.metadata['Name'].lower() for d in m.distributions()}))"
E:\ai\msr\.tmp\iso-venv\Scripts\msr.exe --help
E:\ai\msr\.tmp\iso-venv\Scripts\msr.exe --version
```

| Check | Result |
|---|---|
| Isolated interpreter | `E:\ai\msr\.tmp\iso-venv\Scripts\python.exe`, Python 3.12.11 |
| Import path | `...\iso-venv\Lib\site-packages\msr\__init__.py` |
| Installed distributions | `msr` only |
| Sibling distributions | none of `agent-runtime`, `knowledge-graph-kernel`, `mcr`, `map-runtime` |
| CLI `--help` / `--version` | Exit 0 |

The temporary isolated venv was removed after the check. The project `.venv` remains for local work.

## Ticket outcomes

| Ticket | Outcome |
|---|---|
| MSR-SETUP-001 | Git repository initialized; `.gitignore` excludes secrets, venvs, caches, and databases; no `.env` present |
| MSR-SETUP-002 | `src/msr` package and CLI smoke entry installed; no sibling path dependencies |
| MSR-SETUP-003 | `AGENTS.md` records commands, fail-closed rules, and the MSR-002 stop |
| MSR-SETUP-004 | `docs/INDEX.md`, charter, status, system map, and preserved design bundle are in place |
| MSR-SETUP-005 | `research/INDEX.md` records the audit and open decisions; no experiments started |
| MSR-SETUP-006 | Isolated install, import, CLI, and pytest checks passed |
| MSR-SETUP-007 | This report |
| MSR-001 | Bootstrap acceptance covered by setup evidence |

## What was not done

- No `EnvironmentSpec`, law compiler, SQLite world store, action gateway, clock, or mechanics pack
- No MSR-002 contract work
- No sibling adapters or NOESIS integration
- No live model or network calls
- No architecture approval
- No Git commit

## Known gaps and leftover references

- Architecture revision 0.2 remains a proposal. Open decisions in `docs/architecture.md` are unresolved.
- The owner relocated the design bundle out of `E:\ai\dnd\docs\msr`. Some NOESIS documents still point at `docs/msr/README.md`. Those sibling files were left unchanged.
- `docs/design-handoff.md` keeps the original deferred wording, with a relocation note and repaired sibling links.

## Stop

MSR-002 is not started. Wait for architecture approval.
