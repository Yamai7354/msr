# MSR constitution compiler

**Ticket:** MSR-005  
**Status:** Defined. Compilation produces an immutable constitution. Bootstrap and staging are later steps.

## Input

The compiler accepts an `EnvironmentSpec` and a trusted `PackRegistry`. An omitted switch config selects and records the deterministic reference configuration; an explicit config must name every selected pack and match world/branch scope. Unresolved required decisions fail closed before a constitution is produced.

```mermaid
flowchart LR
  Spec[EnvironmentSpec] --> Compile[compile_constitution]
  Packs[PackRegistry] --> Compile
  Switches[SwitchConfig] --> Compile
  Compile -->|error diagnostics| Fail[No CompiledEnvironment]
  Compile -->|success| Out[Hashed CompiledEnvironment]
```

## Checks

- Pack diagnostics from MSR-004 remain blocking.
- Every selected pack capability must be declared as `enabled`, `disabled`, or `conditional`.
- An enabled capability without a trusted implementation is `unsupported_capability`.
- Law dependencies must exist and must not cycle.
- Law selectors must name a pack mechanic, and the law handler must match that mechanic.
- Predicates and parameters must be declared by the mechanic with matching value types. Conditional capabilities reference matching typed conditional laws. Duplicate capabilities/mechanics and selected exclusions fail closed.
- Overlapping selectors with conflicting or ambiguous effects are rejected unless a broader law explicitly permits a more-specific scoped override.
- There is no precedence based on registration order.

## Output

A successful compile returns an immutable `CompiledEnvironment` with a specification hash, constitution digest, compiled rules, deterministic applicability index, mechanic fingerprints, component schemas, and time policy. Reordered identical input produces the same digest.

Coverage reporting and hash-confirmed bootstrap plans are described in [COVERAGE.md](COVERAGE.md). This compiler does not initialize a world.

The compiled artifact includes full law records, mechanic definitions and effective switch config. Its digest is recomputable using `constitution_hash`; the source specification has a separate hash. Positional visibility pointers preserve relevant array ordering. See [foundation gate](reports/msr-007-hardening.md).
