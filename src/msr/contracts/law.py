"""Law definition contract."""

from typing import Literal

from pydantic import Field

from msr.contracts.base import Identifier, NonEmptyStr, SchemaVersion, StrictModel

LawScopeKind = Literal["world", "region", "entity", "property"]
LawSelectorKind = Literal["phase", "action", "process"]
LawKind = Literal["physical_prohibition", "unavailable_mechanic", "gameplay_policy"]
LawEffect = Literal["permit", "prohibit", "condition"]


class LawDefinition(StrictModel):
    schema_version: SchemaVersion
    law_id: Identifier
    version: NonEmptyStr
    kind: LawKind
    scope_kind: LawScopeKind
    scope_id: Identifier | None = None
    selector_kind: LawSelectorKind
    selector_id: Identifier
    predicates: dict[str, str | int | bool] = Field(default_factory=dict)
    parameters: dict[str, str | int | bool] = Field(default_factory=dict)
    dependencies: tuple[Identifier, ...] = ()
    exclusions: tuple[Identifier, ...] = ()
    permitted_effects: tuple[LawEffect, ...]
    permitted_overrides: tuple[Identifier, ...] = ()
    handler_id: Identifier
    handler_version: NonEmptyStr
    source: NonEmptyStr
