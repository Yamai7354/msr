"""Action request contract. Request values do not confer permissions."""

from msr.contracts.base import (
    ContentHash,
    Identifier,
    NonNegativeInt,
    SchemaVersion,
    StrictModel,
)


class ActionRequest(StrictModel):
    schema_version: SchemaVersion
    request_id: Identifier
    world_id: Identifier
    branch_id: Identifier
    expected_revision: NonNegativeInt
    constitution_hash: ContentHash
    actor_id: Identifier
    target_ids: tuple[Identifier, ...]
    action_type: Identifier
    params: dict[str, str | int | bool]
    intent: str
    causal_refs: tuple[Identifier, ...] = ()
