"""World event contract. Wall-clock audit time is separate from logical time."""

from typing import Literal

from msr.contracts.base import (
    Identifier,
    NonNegativeInt,
    SchemaVersion,
    StrictModel,
)

EventVisibility = Literal["public", "private", "scoped"]


class TypedEffect(StrictModel):
    effect_type: Identifier
    target_id: Identifier
    values: dict[str, str | int | bool]


class WorldEvent(StrictModel):
    schema_version: SchemaVersion
    event_id: Identifier
    causal_parents: tuple[Identifier, ...]
    world_id: Identifier
    branch_id: Identifier
    committed_revision: NonNegativeInt
    happened_at: NonNegativeInt
    due_at: NonNegativeInt | None = None
    kind: Identifier
    affected_entities: tuple[Identifier, ...]
    effects: tuple[TypedEffect, ...]
    visibility: EventVisibility
    law_id: Identifier
    law_version: str
    audit_wall_clock: str | None = None
