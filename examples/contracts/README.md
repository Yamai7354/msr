# MSR contract examples

Schema version `1.0.0`. These files are valid examples of the MSR contracts. The environment example declares the `resource.transfer` capability required by compilation. They can be compiled and bootstrapped in tests. They are not a finished playable world, and action staging still does not commit effects.

| File | Contract |
|---|---|
| [environment.json](environment.json) | `EnvironmentSpec` |
| [law.json](law.json) | `LawDefinition` |
| [entity.json](entity.json) | `EntityRecord` |
| [action_request.json](action_request.json) | `ActionRequest` |
| [host_grant.json](host_grant.json) | `HostGrant` |
| [receipt.json](receipt.json) | `ActionReceipt` |
| [event.json](event.json) | `WorldEvent` |
| [observation.json](observation.json) | `ObservationEnvelope` |
| [draft_decision.json](draft_decision.json) | `DraftDecision` |

Host grants are separate from action requests. An action payload that includes grant fields is rejected.
