"""Trusted mechanic-pack manifests. No executable player text."""

from typing import Literal

from pydantic import Field, model_validator

from msr.contracts.base import Identifier, NonEmptyStr, SchemaVersion, StrictModel
from msr.protocol.switches import SwitchMode

ValueType = Literal["string", "integer", "boolean", "entity_ref"]
DefinitionKind = Literal["action", "process", "property"]


class ComponentField(StrictModel):
    name: Identifier
    value_type: ValueType
    minimum: int | None = None
    maximum: int | None = None

    @model_validator(mode="after")
    def validate_bounds(self) -> "ComponentField":
        if self.value_type != "integer" and (self.minimum is not None or self.maximum is not None):
            raise ValueError("numeric bounds require an integer component field")
        if self.minimum is not None and self.maximum is not None and self.minimum > self.maximum:
            raise ValueError("component minimum exceeds maximum")
        return self

    def accepts(self, value: object, references: set[str]) -> bool:
        if self.value_type == "entity_ref":
            return isinstance(value, str) and value in references
        if self.value_type == "integer":
            return (
                type(value) is int
                and (self.minimum is None or value >= self.minimum)
                and (self.maximum is None or value <= self.maximum)
            )
        return type(value) is {"string": str, "boolean": bool}[self.value_type]


class ComponentSchema(StrictModel):
    schema_id: Identifier
    schema_version: NonEmptyStr
    fields: tuple[ComponentField, ...]

    @model_validator(mode="after")
    def fields_are_unique(self) -> "ComponentSchema":
        names = [field.name for field in self.fields]
        if len(names) != len(set(names)):
            raise ValueError("duplicate component field")
        return self


class DeclaredWrite(StrictModel):
    schema_id: Identifier
    field: Identifier


class MechanicDefinition(StrictModel):
    definition_id: Identifier
    kind: DefinitionKind
    required_capabilities: tuple[Identifier, ...] = ()
    supported_predicates: dict[Identifier, ValueType] = Field(default_factory=dict)
    supported_parameters: dict[Identifier, ValueType] = Field(default_factory=dict)
    action_parameters: dict[Identifier, ValueType] = Field(default_factory=dict)
    allowed_writes: tuple[DeclaredWrite, ...] = ()
    handler_id: Identifier
    handler_version: NonEmptyStr


class PackDependency(StrictModel):
    pack_id: Identifier
    version: NonEmptyStr


class PackManifest(StrictModel):
    schema_version: SchemaVersion
    pack_id: Identifier
    version: NonEmptyStr
    supported_modes: tuple[SwitchMode, ...]
    dependencies: tuple[PackDependency, ...] = ()
    component_schemas: tuple[ComponentSchema, ...] = ()
    definitions: tuple[MechanicDefinition, ...] = ()

    @model_validator(mode="after")
    def declarations_are_unique(self) -> "PackManifest":
        if not self.supported_modes:
            raise ValueError("supported_modes is required")
        schema_ids = [schema.schema_id for schema in self.component_schemas]
        definition_ids = [item.definition_id for item in self.definitions]
        handler_ids = [item.handler_id for item in self.definitions]
        if len(schema_ids) != len(set(schema_ids)):
            raise ValueError("duplicate component schema")
        if len(definition_ids) != len(set(definition_ids)):
            raise ValueError("duplicate mechanic definition")
        if len(handler_ids) != len(set(handler_ids)):
            raise ValueError("duplicate handler")
        return self


FORBIDDEN_PAYLOAD_KEYS = frozenset(
    {
        "code",
        "source",
        "python",
        "executable",
        "eval",
        "handler_source",
        "script",
    }
)
