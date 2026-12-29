# MSR trusted pack registry

**Ticket:** MSR-004  
**Status:** Defined. Packs declare mechanics. They do not execute player code.

## Registration

A host registers a `PackManifest` and, separately, trusted Python callables. Manifest JSON may declare IDs, versions, component schemas, mechanic definitions, allowed writes, and handler IDs. Fields such as `code`, `python`, or `script` are rejected.

```mermaid
flowchart LR
  Manifest[PackManifest JSON] --> Registry[PackRegistry]
  Callable[Trusted handler callable] --> Registry
  Registry --> Resolve[resolve pinned PackRefs]
  Resolve --> Ok[No diagnostics]
  Resolve --> Fail[missing_pack, unsupported_version, missing_handler, duplicate_handler, incompatible_schema]
```

## Resolution

`resolve(selected, switches)` checks exact versions, supported modes, dependencies, cycles, component schema fingerprints, and handler registration. A disabled pack cannot supply mechanics. See [MSR-004 verification](reports/msr-004-packs.md) and the example [resource pack](../examples/packs/resource.json).

The compiler and gateway consume this registry. Gameplay pack implementations remain MSR-018 work.
