# Project Charter

## Coordinates

MSR exists to give agents a bounded artificial environment with executable laws. A finished runtime would compile a versioned environment specification, decide legal effects, advance logical time, and publish durable consequences.

## Why it matters

The surrounding projects can propose actions, store knowledge, model minds, and process observations. None of them currently owns artificial environmental causality as an independent authority.

## Complete-system picture

One unchanged runtime runs a minimal agent-testing environment, a domestic routine, and a bounded autonomous environment. Manual, stepped, and recorded real-time clocks drive the same scheduler. Replay uses recorded inputs. Unknown or unsupported mechanics fail closed. No LLM or sibling import is required.

## Ownership

MSR would own executable environmental laws, objective world state, logical time, committed effects, receipts, and scoped observations.

Other projects keep their own authority:

- MCR or a client mind: intention, belief, private memory
- MAR or the host: tool permissions, budgets, orchestration
- MAP or an observation client: perception and attention
- KGK: knowledge statements and lineage
- NOESIS: genre content, quests, story, and player UI

## Infrastructure position

MSR is intended as a standalone package. Future adapters may offer receipts and scoped events to sibling projects. Those adapters are optional and unauthorized. NOESIS integration is out of scope.

## Important assumptions

- Name and path `MSR` at `E:\ai\msr` are approved
- V1 is local Python with a SQLite reference backend and discrete symbolic time
- Architecture revision 0.2 is approved
- Each compiled profile declares its own logical unit and quantum
- First implemented pack list remains MSR-018 work
