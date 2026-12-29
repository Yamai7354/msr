"""Scoped observation envelope. Not the full internal event by default."""

from msr.contracts.base import (
    Identifier,
    JsonPointer,
    NonNegativeInt,
    Provenance,
    SchemaVersion,
    StrictModel,
)


class ObservationEnvelope(StrictModel):
    schema_version: SchemaVersion
    observer_id: Identifier
    event_id: Identifier
    world_id: Identifier
    branch_id: Identifier
    happened_at: NonNegativeInt
    observed_at: NonNegativeInt
    evidence: dict[str, str | int | bool]
    redacted_fields: tuple[JsonPointer, ...]
    provenance: Provenance
