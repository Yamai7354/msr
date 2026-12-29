# Architecture approval

**Date:** 2026-12-28  
**Decision:** Approved  
**Document:** [architecture.md](architecture.md), revision 0.2

The owner approved the proposed MSR architecture so standalone implementation can begin with MSR-002.

## Confirmed

- Runtime name and path: `MSR` at `E:\ai\msr`, package `msr`
- V1 is local Python with a SQLite reference backend
- V1 time is a discrete symbolic abstraction
- NOESIS migration remains out of scope
- Shared versus private creator-world privacy stays at the consumer level
- MSR provides world/branch scope and authorized observations, not public server auth

## Still per specification, not a universal constant

- Each compiled profile declares its own integer logical unit and quantum. There is no universal in-game minute.
- Each `EnvironmentSpec` must pin exact pack versions. The first implemented pack list is still MSR-018 work.
- A neutral host-side content service remains a later decision. MSR is not a universal authored content catalog.

## Not authorized by this approval

- Sibling adapters MSR-021 through MSR-023
- NOESIS integration
- Live model calls
