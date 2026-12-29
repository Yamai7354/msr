"""Entity schema declarations used by EnvironmentSpec."""

from msr.contracts.base import Identifier, NonEmptyStr, StrictModel


class EntitySchema(StrictModel):
    type_id: Identifier
    schema_version: NonEmptyStr
    component_ids: tuple[Identifier, ...]
