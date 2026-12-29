"""Compiled constitution records. Immutable after a successful compile."""

from typing import Literal

from msr.contracts.base import (
    ContentHash,
    Identifier,
    NonEmptyStr,
    PositiveInt,
    SchemaVersion,
    StrictModel,
)
from msr.contracts.draft import DraftDecision
from msr.contracts.environment import CapabilityDeclaration
from msr.contracts.law import LawDefinition, LawScopeKind, LawSelectorKind
from msr.packs.models import ComponentSchema, MechanicDefinition
from msr.protocol.switches import SwitchConfig

CompileSeverity = Literal["error", "warning"]


class CompileDiagnostic(StrictModel):
    severity: CompileSeverity
    code: Identifier
    message: NonEmptyStr
    path: NonEmptyStr
    rule_id: Identifier | None = None
    pack_id: Identifier | None = None
    suggestion: NonEmptyStr | None = None


class CompiledRule(LawDefinition):
    specificity: int


class ApplicabilityEntry(StrictModel):
    selector_kind: LawSelectorKind
    selector_id: Identifier
    law_id: Identifier
    scope_kind: LawScopeKind
    scope_id: Identifier | None = None
    specificity: int
    rank: int


class MechanicFingerprint(StrictModel):
    pack_id: Identifier
    pack_version: NonEmptyStr
    definition_id: Identifier
    handler_id: Identifier
    handler_version: NonEmptyStr
    definition: MechanicDefinition


class TimePolicy(StrictModel):
    logical_time_unit: Identifier
    logical_quantum: PositiveInt


class CompiledEnvironment(StrictModel):
    schema_version: SchemaVersion
    environment_id: Identifier
    specification_hash: ContentHash
    constitution_digest: ContentHash
    time_policy: TimePolicy
    selected_packs: tuple[tuple[Identifier, NonEmptyStr], ...]
    capabilities: tuple[CapabilityDeclaration, ...]
    rules: tuple[CompiledRule, ...]
    applicability_index: tuple[ApplicabilityEntry, ...]
    mechanic_fingerprints: tuple[MechanicFingerprint, ...]
    component_schemas: tuple[ComponentSchema, ...]
    switch_config: SwitchConfig
    diagnostics: tuple[CompileDiagnostic, ...] = ()


class CompileResult(StrictModel):
    compiled: CompiledEnvironment | None
    diagnostics: tuple[CompileDiagnostic, ...]


class ReviewContract(StrictModel):
    specification_hash: ContentHash
    constitution_digest: ContentHash
    draft_hash: ContentHash
    review_hash: ContentHash


class CoverageReport(StrictModel):
    compiled: CompiledEnvironment | None
    review: ReviewContract | None
    diagnostics: tuple[CompileDiagnostic, ...]
    excluded_keys: tuple[Identifier, ...]
    optional_unknowns: tuple[Identifier, ...]
    genre_text: tuple[NonEmptyStr, ...]
    implied_mechanics: tuple[Identifier, ...]
    activation_blocked: bool
    decisions: tuple[DraftDecision, ...]


class BootstrapPlan(StrictModel):
    environment_id: Identifier
    specification_hash: ContentHash
    constitution_digest: ContentHash
    review_hash: ContentHash
    selected_packs: tuple[tuple[Identifier, NonEmptyStr], ...]
    confirmed_hash: ContentHash
    confirmed_review_hash: ContentHash
    decisions: tuple[DraftDecision, ...]
