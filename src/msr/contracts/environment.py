"""Environment specification contract."""

from typing import Literal

from pydantic import Field, model_validator

from msr.contracts.base import (
    Identifier,
    NonNegativeInt,
    PackRef,
    PositiveInt,
    Provenance,
    Quantity,
    Rate,
    SchemaVersion,
    ScopedRef,
    StrictModel,
    TemplateRef,
    VisibilityPolicy,
)
from msr.contracts.entity import EntityRecord
from msr.contracts.law import LawDefinition
from msr.contracts.law_schema import EntitySchema

CapabilityStatus = Literal["enabled", "disabled", "conditional"]


class CapabilityDeclaration(StrictModel):
    capability_id: Identifier
    status: CapabilityStatus
    condition: Identifier | None = None


class ResourceSeed(StrictModel):
    resource_id: Identifier
    owner: ScopedRef
    quantity: Quantity


class RelationSeed(StrictModel):
    relation_id: Identifier
    kind: Identifier
    source: ScopedRef
    target: ScopedRef


class EnvironmentSpec(StrictModel):
    schema_version: SchemaVersion
    environment_id: Identifier
    seed: NonNegativeInt
    logical_time_unit: Identifier
    logical_quantum: PositiveInt
    real_time_rate: Rate | None = None
    selected_packs: tuple[PackRef, ...]
    capabilities: tuple[CapabilityDeclaration, ...] = ()
    laws: tuple[LawDefinition, ...]
    entity_schemas: tuple[EntitySchema, ...]
    initial_entities: tuple[EntityRecord, ...]
    initial_resources: tuple[ResourceSeed, ...] = ()
    initial_relations: tuple[RelationSeed, ...] = ()
    provenance: Provenance
    visibility: VisibilityPolicy
    content_templates: tuple[TemplateRef, ...] = ()
    unresolved_required: tuple[str, ...] = Field(default_factory=tuple)

    @model_validator(mode="after")
    def required_fields_must_be_resolved(self) -> "EnvironmentSpec":
        if self.unresolved_required:
            raise ValueError("unresolved required field may not compile")
        if not self.selected_packs:
            raise ValueError("selected exact pack versions are required")
        return self
