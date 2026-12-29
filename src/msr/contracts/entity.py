"""Entity record contract."""

from typing import Literal

from msr.contracts.base import (
    Identifier,
    NonEmptyStr,
    Provenance,
    Quantity,
    SchemaVersion,
    ScopedRef,
    StrictModel,
    TemplateRef,
)

LifecycleStatus = Literal["active", "contained", "retired", "destroyed"]
EntityKind = Literal["instance", "template"]


class ComponentValue(StrictModel):
    schema_id: Identifier
    schema_version: NonEmptyStr
    values: dict[str, str | int | bool]


class EntityRecord(StrictModel):
    schema_version: SchemaVersion
    entity_id: Identifier
    world_id: Identifier
    branch_id: Identifier
    kind: EntityKind
    type_id: Identifier
    type_schema_version: NonEmptyStr
    components: tuple[ComponentValue, ...]
    lifecycle: LifecycleStatus
    containment: ScopedRef | None = None
    ownership: ScopedRef | None = None
    template: TemplateRef | None = None
    creation_event_id: Identifier
    provenance: Provenance
    quantities: tuple[Quantity, ...] = ()
