# Modular Simulation Runtime (MSR)

MSR is a standalone runtime that compiles executable environmental laws, bootstraps canonical world state, and stages trusted actions against that state. It is not a game, cognition engine, graph database, or agent orchestrator.

**Current state:** architecture approved. Contracts, protocol, packs, compiler, coverage, SQLite bootstrap, and a staged action gateway are published. Atomic action commits, receipts, clocks, and observations are not implemented.

## Start here

1. [Documentation index](docs/INDEX.md)
2. [Project charter](docs/PROJECT_CHARTER.md)
3. [Project status](docs/PROJECT_STATUS.md)
4. [Current diagrams](docs/DIAGRAMS.md)
5. [Architecture](docs/architecture.md)
6. [Implementation backlog](docs/tickets.md)

## Current flow

```mermaid
flowchart LR
  Spec[EnvironmentSpec] --> Compile[Compiler]
  Packs[Trusted packs] --> Compile
  Compile --> Cover[Coverage and review hashes]
  Cover --> Boot[SQLite bootstrap]
  Boot --> Stage[Staged action gateway]
  Grant[HostGrant] --> Stage
```

## Bootstrap commands

```powershell
uv sync --python 3.12
uv run msr --help
uv run msr status
uv run pytest
```

The CLI reports package status and exits. Compilation, bootstrap, and action staging are library calls. The CLI does not commit actions or advance time.

## Scope

This repository owns environmental authority. Cognition, tools, knowledge projection, perception, and game presentation stay in their owning projects. Sibling adapters are deferred.
