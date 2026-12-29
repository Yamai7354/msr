"""Compile an environment specification into a hash-pinned constitution."""

from collections.abc import Mapping
from typing import Any

from msr.compiler.models import (
    ApplicabilityEntry,
    CompiledEnvironment,
    CompileDiagnostic,
    CompiledRule,
    CompileResult,
    CompileSeverity,
    MechanicFingerprint,
    TimePolicy,
)
from msr.contracts.base import PackRef
from msr.contracts.environment import CapabilityDeclaration, EnvironmentSpec
from msr.contracts.errors import ContractError
from msr.contracts.law import LawDefinition
from msr.contracts.parse import parse_contract
from msr.packs.models import MechanicDefinition, PackManifest
from msr.packs.registry import PackRegistry
from msr.protocol.canonical import digest
from msr.protocol.errors import ProtocolError
from msr.protocol.references import validate_environment_identities
from msr.protocol.switches import ModuleSwitch, SwitchConfig

SCOPE_RANK = {"world": 0, "region": 1, "property": 1, "entity": 2}


def specification_hash(spec: EnvironmentSpec) -> str:
    return digest(_canonical_spec(spec))


def compile_constitution(
    payload: EnvironmentSpec | Mapping[str, Any],
    registry: PackRegistry,
    switches: SwitchConfig | None = None,
) -> CompileResult:
    diagnostics: list[CompileDiagnostic] = []
    spec = _parse_spec(payload, diagnostics)
    if spec is None:
        return CompileResult(compiled=None, diagnostics=tuple(diagnostics))

    try:
        validate_environment_identities(spec)
    except ProtocolError as exc:
        diagnostics.append(
            _diag(
                "error", "invalid_identity", str(exc), "/environment", suggestion="Fix identities."
            )
        )
        return CompileResult(compiled=None, diagnostics=tuple(diagnostics))

    selected = tuple(sorted(spec.selected_packs, key=lambda item: (item.pack_id, item.version)))
    branches = {entity.branch_id for entity in spec.initial_entities}
    if len(branches) != 1:
        return CompileResult(
            compiled=None,
            diagnostics=(
                _diag(
                    "error",
                    "invalid_branch",
                    "compile requires exactly one initial branch",
                    "/initial_entities",
                ),
            ),
        )
    branch = next(iter(branches))
    if switches is None:
        switches = SwitchConfig(
            schema_version=spec.schema_version,
            config_id="switch.reference",
            version="1.0.0",
            world_id=spec.environment_id,
            branch_id=branch,
            switches=tuple(
                ModuleSwitch(module_id=pin.pack_id, mode="deterministic") for pin in selected
            ),
        )
    else:
        try:
            switches = SwitchConfig.model_validate_json(switches.model_dump_json())
        except (ValueError, ProtocolError) as exc:
            return CompileResult(
                compiled=None,
                diagnostics=(_diag("error", "invalid_switch", str(exc), "/switches"),),
            )
        if switches.world_id != spec.environment_id or switches.branch_id != branch:
            return CompileResult(
                compiled=None,
                diagnostics=(
                    _diag(
                        "error",
                        "invalid_switch_scope",
                        "switch configuration scope mismatch",
                        "/switches",
                    ),
                ),
            )
        switches = switches.model_copy(
            update={"switches": tuple(sorted(switches.switches, key=lambda item: item.module_id))}
        )
    pack_diagnostics = registry.resolve(selected, switches)
    # Installed mechanics and constitutional permissions are independent.
    # An inactive pack may remain pinned only when none of its capabilities
    # are canonically available and no active dependency requires it.
    mode_by_pack = {item.module_id: item.mode for item in switches.switches}
    status_by_capability = {item.capability_id: item.status for item in spec.capabilities}
    selected_manifests = _manifests(registry, selected)
    for item in pack_diagnostics:
        if item.code in {"disabled_pack", "shadow_pack"}:
            manifest = next(
                (entry for entry in selected_manifests if entry.pack_id == item.pack_id), None
            )
            if manifest is not None:
                capabilities = {
                    capability
                    for definition in manifest.definitions
                    for capability in (*definition.required_capabilities, definition.definition_id)
                }
                required_by_active = any(
                    mode_by_pack.get(entry.pack_id) in {"active", "deterministic"}
                    and any(dep.pack_id == manifest.pack_id for dep in entry.dependencies)
                    for entry in selected_manifests
                )
                if not required_by_active and all(
                    status_by_capability.get(capability) == "disabled"
                    for capability in capabilities
                ):
                    continue
        diagnostics.append(
            CompileDiagnostic(
                severity="error",
                code=item.code,
                message=item.message,
                path=f"/selected_packs/{item.pack_id or 'unknown'}",
                pack_id=item.pack_id,
                suggestion="Pin a registered trusted pack version and handler.",
            )
        )

    if diagnostics:
        return CompileResult(compiled=None, diagnostics=tuple(diagnostics))
    manifests = selected_manifests
    mechanics = _mechanics(manifests)
    diagnostics.extend(_capability_diagnostics(spec, mechanics))
    diagnostics.extend(_schema_diagnostics(spec, manifests))
    diagnostics.extend(_law_diagnostics(spec, mechanics, manifests))

    errors = tuple(item for item in diagnostics if item.severity == "error")
    if errors:
        return CompileResult(compiled=None, diagnostics=tuple(diagnostics))

    compiled = _build_compiled(spec, selected, manifests, mechanics, switches)
    return CompileResult(compiled=compiled, diagnostics=())


def _parse_spec(
    payload: EnvironmentSpec | Mapping[str, Any],
    diagnostics: list[CompileDiagnostic],
) -> EnvironmentSpec | None:
    if isinstance(payload, EnvironmentSpec):
        payload = payload.model_dump(mode="json")
    if not isinstance(payload, Mapping):
        diagnostics.append(
            _diag("error", "invalid_spec", "environment payload must be an object", "/")
        )
        return None
    unresolved = payload.get("unresolved_required") or []
    if unresolved:
        diagnostics.append(
            _diag(
                "error",
                "unresolved_required",
                "unresolved required decision may not compile",
                "/unresolved_required",
                suggestion="Resolve every required decision before compilation.",
            )
        )
        return None
    try:
        return parse_contract(EnvironmentSpec, payload)
    except ContractError as exc:
        diagnostics.append(_diag("error", "invalid_spec", str(exc), "/"))
        return None


def _manifests(registry: PackRegistry, selected: tuple[PackRef, ...]) -> tuple[PackManifest, ...]:
    found: list[PackManifest] = []
    for pin in selected:
        manifest = registry.get_manifest(pin.pack_id, pin.version)
        if manifest is not None:
            found.append(manifest)
    return tuple(found)


def _mechanics(
    manifests: tuple[PackManifest, ...],
) -> dict[tuple[str, str], tuple[PackManifest, MechanicDefinition]]:
    found: dict[tuple[str, str], tuple[PackManifest, MechanicDefinition]] = {}
    for manifest in manifests:
        for definition in manifest.definitions:
            found[(definition.kind, definition.definition_id)] = (manifest, definition)
    return found


def _capability_diagnostics(
    spec: EnvironmentSpec,
    mechanics: dict[tuple[str, str], tuple[PackManifest, MechanicDefinition]],
) -> list[CompileDiagnostic]:
    diagnostics: list[CompileDiagnostic] = []
    declared: dict[str, CapabilityDeclaration] = {}
    implemented = {
        capability
        for _manifest, definition in mechanics.values()
        for capability in (*definition.required_capabilities, definition.definition_id)
    }
    covered = {
        capability
        for law in spec.laws
        if (law.selector_kind, law.selector_id) in mechanics
        for capability in (
            *mechanics[(law.selector_kind, law.selector_id)][1].required_capabilities,
            law.selector_id,
        )
    }
    for index, capability in enumerate(spec.capabilities):
        path = f"/capabilities/{index}"
        prior = declared.get(capability.capability_id)
        if prior is not None:
            diagnostics.append(
                _diag(
                    "error",
                    "conflicting_capability",
                    f"conflicting capability status: {capability.capability_id}",
                    path,
                    suggestion="Declare one enabled, disabled, or conditional status.",
                )
            )
        declared[capability.capability_id] = capability
        if capability.status == "conditional" and capability.condition is None:
            diagnostics.append(
                _diag(
                    "error",
                    "unresolved_required",
                    f"conditional capability needs a condition: {capability.capability_id}",
                    path,
                    suggestion="Supply the typed condition or choose enabled or disabled.",
                )
            )
        if capability.status != "disabled" and capability.capability_id not in implemented:
            diagnostics.append(
                _diag(
                    "error",
                    "unsupported_capability",
                    f"unsupported capability: {capability.capability_id}",
                    path,
                    suggestion="Select a trusted pack that implements this capability.",
                )
            )
        if (
            capability.status != "disabled"
            and capability.capability_id in implemented
            and capability.capability_id not in covered
        ):
            diagnostics.append(
                _diag(
                    "error",
                    "missing_law",
                    f"no law covers enabled capability: {capability.capability_id}",
                    path,
                )
            )
        if capability.status == "conditional" and capability.condition is not None:
            matching = [
                law
                for law in spec.laws
                if law.law_id == capability.condition
                and law.predicates
                and "condition" in law.permitted_effects
                and (law.selector_kind, law.selector_id) in mechanics
                and capability.capability_id
                in (
                    *mechanics[(law.selector_kind, law.selector_id)][1].required_capabilities,
                    law.selector_id,
                )
            ]
            if not matching:
                diagnostics.append(
                    _diag(
                        "error",
                        "unsupported_condition",
                        "condition must reference a matching typed conditional law",
                        path,
                    )
                )
        elif capability.condition is not None:
            diagnostics.append(
                _diag(
                    "error",
                    "invalid_condition",
                    "only conditional capabilities may name a condition",
                    path,
                )
            )
    for capability_id in sorted(implemented):
        if capability_id not in declared:
            diagnostics.append(
                _diag(
                    "error",
                    "unresolved_required",
                    f"capability decision is required: {capability_id}",
                    "/capabilities",
                    suggestion="Declare the capability as enabled, disabled, or conditional.",
                )
            )
    return diagnostics


def _law_diagnostics(
    spec: EnvironmentSpec,
    mechanics: dict[tuple[str, str], tuple[PackManifest, MechanicDefinition]],
    manifests: tuple[PackManifest, ...],
) -> list[CompileDiagnostic]:
    diagnostics: list[CompileDiagnostic] = []
    laws = {law.law_id: law for law in spec.laws}
    entity_ids = {entity.entity_id for entity in spec.initial_entities}
    schema_ids = {
        schema.schema_id for manifest in manifests for schema in manifest.component_schemas
    }
    graph = {law.law_id: law.dependencies for law in spec.laws}

    for index, law in enumerate(spec.laws):
        path = f"/laws/{index}"
        diagnostics.extend(_scope_diagnostics(law, path, entity_ids, schema_ids))
        for dependency in law.dependencies:
            if dependency not in laws:
                diagnostics.append(
                    _diag(
                        "error",
                        "missing_dependency",
                        f"missing law dependency: {law.law_id} requires {dependency}",
                        path,
                        rule_id=law.law_id,
                        suggestion="Add the required law or remove the dependency.",
                    )
                )
        for excluded in law.exclusions:
            if excluded in laws:
                diagnostics.append(
                    _diag(
                        "error",
                        "conflicting_exclusion",
                        f"selected law {law.law_id} excludes selected law {excluded}",
                        path,
                        rule_id=law.law_id,
                    )
                )
        mechanic = mechanics.get((law.selector_kind, law.selector_id))
        if mechanic is None:
            diagnostics.append(
                _diag(
                    "error",
                    "missing_resolver",
                    f"missing resolver for {law.selector_kind}:{law.selector_id}",
                    path,
                    rule_id=law.law_id,
                    suggestion="Select a pack that declares this action, process, or phase.",
                )
            )
            continue
        _manifest, definition = mechanic
        if (
            law.handler_id != definition.handler_id
            or law.handler_version != definition.handler_version
        ):
            diagnostics.append(
                _diag(
                    "error",
                    "missing_handler",
                    f"law handler does not match pack mechanic: {law.law_id}",
                    path,
                    rule_id=law.law_id,
                    pack_id=_manifest.pack_id,
                )
            )
        for category, values, supported in (
            ("predicate", law.predicates, definition.supported_predicates),
            ("parameter", law.parameters, definition.supported_parameters),
        ):
            for name, value in values.items():
                expected = supported.get(name)
                if expected is None:
                    code = f"unsupported_{category}"
                elif not _matches_type(value, expected) or (
                    expected == "entity_ref" and value not in entity_ids
                ):
                    code = f"invalid_{category}_type"
                else:
                    continue
                diagnostics.append(
                    _diag(
                        "error",
                        code,
                        f"invalid {category}: {name}",
                        f"{path}/{category}s/{name}",
                        rule_id=law.law_id,
                        pack_id=_manifest.pack_id,
                    )
                )

    diagnostics.extend(_cycle_diagnostics(graph))
    diagnostics.extend(_selector_diagnostics(spec.laws))
    return diagnostics


def _matches_type(value: object, expected: str) -> bool:
    return (
        type(value) is {"integer": int, "boolean": bool, "string": str, "entity_ref": str}[expected]
    )


def _schema_diagnostics(
    spec: EnvironmentSpec, manifests: tuple[PackManifest, ...]
) -> list[CompileDiagnostic]:
    known = {
        schema.schema_id: schema for manifest in manifests for schema in manifest.component_schemas
    }
    diagnostics = []
    for schema in spec.entity_schemas:
        for component in schema.component_ids:
            if component not in known:
                diagnostics.append(
                    _diag(
                        "error",
                        "unknown_component_schema",
                        f"unknown component schema: {component}",
                        "/entity_schemas",
                    )
                )
    for manifest in manifests:
        for definition in manifest.definitions:
            for write in definition.allowed_writes:
                schema = known.get(write.schema_id)
                if schema is None or write.field not in {field.name for field in schema.fields}:
                    diagnostics.append(
                        _diag(
                            "error",
                            "unknown_declared_write",
                            f"unknown declared write: {write.schema_id}.{write.field}",
                            "/selected_packs",
                            pack_id=manifest.pack_id,
                        )
                    )
    return diagnostics


def _scope_diagnostics(
    law: LawDefinition,
    path: str,
    entity_ids: set[str],
    schema_ids: set[str],
) -> list[CompileDiagnostic]:
    if law.scope_kind == "world":
        if law.scope_id is not None:
            return [
                _diag(
                    "error",
                    "invalid_scope",
                    f"world scope cannot name a scope id: {law.law_id}",
                    path,
                    rule_id=law.law_id,
                )
            ]
        return []
    if law.scope_id is None:
        return [
            _diag(
                "error",
                "invalid_scope",
                f"{law.scope_kind} scope requires a scope id: {law.law_id}",
                path,
                rule_id=law.law_id,
            )
        ]
    if law.scope_kind in {"region", "entity"} and law.scope_id not in entity_ids:
        return [
            _diag(
                "error",
                "invalid_scope",
                f"missing scope entity: {law.scope_id}",
                path,
                rule_id=law.law_id,
            )
        ]
    if law.scope_kind == "property" and law.scope_id not in schema_ids:
        return [
            _diag(
                "error",
                "invalid_scope",
                f"missing property schema: {law.scope_id}",
                path,
                rule_id=law.law_id,
            )
        ]
    return []


def _cycle_diagnostics(graph: dict[str, tuple[str, ...]]) -> list[CompileDiagnostic]:
    diagnostics: list[CompileDiagnostic] = []
    visiting: set[str] = set()
    visited: set[str] = set()

    def walk(law_id: str, trail: tuple[str, ...]) -> None:
        if law_id in visiting:
            diagnostics.append(
                _diag(
                    "error",
                    "cyclic_rules",
                    "cyclic rules: " + " -> ".join((*trail, law_id)),
                    "/laws",
                    rule_id=law_id,
                    suggestion="Remove the circular law dependency.",
                )
            )
            return
        if law_id in visited or law_id not in graph:
            return
        visiting.add(law_id)
        for child in graph[law_id]:
            walk(child, (*trail, law_id))
        visiting.remove(law_id)
        visited.add(law_id)

    for law_id in sorted(graph):
        walk(law_id, ())
    return diagnostics


def _selector_diagnostics(laws: tuple[LawDefinition, ...]) -> list[CompileDiagnostic]:
    diagnostics: list[CompileDiagnostic] = []
    ordered = sorted(laws, key=lambda item: item.law_id)
    for index, left in enumerate(ordered):
        for right in ordered[index + 1 :]:
            if left.selector_kind != right.selector_kind or left.selector_id != right.selector_id:
                continue
            if not _scopes_overlap(left, right):
                continue
            if _lawful_override(left, right) or _lawful_override(right, left):
                continue
            if set(left.permitted_effects) != set(right.permitted_effects):
                diagnostics.append(
                    _diag(
                        "error",
                        "conflicting_selectors",
                        f"conflicting selectors: {left.law_id} and {right.law_id}",
                        "/laws",
                        rule_id=left.law_id,
                        suggestion="Permit an explicit more-specific override or align effects.",
                    )
                )
            elif left.scope_kind == right.scope_kind and left.scope_id == right.scope_id:
                diagnostics.append(
                    _diag(
                        "error",
                        "conflicting_selectors",
                        f"ambiguous overlap: {left.law_id} and {right.law_id}",
                        "/laws",
                        rule_id=left.law_id,
                        suggestion="Keep one law for this selector and scope.",
                    )
                )
        for override_id in left.permitted_overrides:
            override = next((item for item in laws if item.law_id == override_id), None)
            if override is None:
                diagnostics.append(
                    _diag(
                        "error",
                        "missing_dependency",
                        f"missing override law: {override_id}",
                        "/laws",
                        rule_id=left.law_id,
                    )
                )
            elif not _lawful_override(left, override):
                diagnostics.append(
                    _diag(
                        "error",
                        "invalid_override",
                        f"override is not a more-specific scoped law: {override_id}",
                        "/laws",
                        rule_id=left.law_id,
                    )
                )
    return diagnostics


def _scopes_overlap(left: LawDefinition, right: LawDefinition) -> bool:
    if left.scope_kind == "world" or right.scope_kind == "world":
        return True
    if left.scope_kind == right.scope_kind:
        return left.scope_id == right.scope_id
    return True


def _lawful_override(broader: LawDefinition, specific: LawDefinition) -> bool:
    if specific.law_id not in broader.permitted_overrides:
        return False
    if (
        broader.selector_kind != specific.selector_kind
        or broader.selector_id != specific.selector_id
    ):
        return False
    return SCOPE_RANK[specific.scope_kind] > SCOPE_RANK[broader.scope_kind]


def _build_compiled(
    spec: EnvironmentSpec,
    selected: tuple[PackRef, ...],
    manifests: tuple[PackManifest, ...],
    mechanics: dict[tuple[str, str], tuple[PackManifest, MechanicDefinition]],
    switches: SwitchConfig,
) -> CompiledEnvironment:
    rules = tuple(
        sorted(
            (
                CompiledRule(**law.model_dump(), specificity=SCOPE_RANK[law.scope_kind])
                for law in spec.laws
            ),
            key=lambda item: item.law_id,
        )
    )
    index_source = sorted(
        rules,
        key=lambda item: (item.selector_kind, item.selector_id, -item.specificity, item.law_id),
    )
    applicability = tuple(
        ApplicabilityEntry(
            selector_kind=rule.selector_kind,
            selector_id=rule.selector_id,
            law_id=rule.law_id,
            scope_kind=rule.scope_kind,
            scope_id=rule.scope_id,
            specificity=rule.specificity,
            rank=rank,
        )
        for rank, rule in enumerate(index_source)
    )
    fingerprints = tuple(
        sorted(
            (
                MechanicFingerprint(
                    pack_id=manifest.pack_id,
                    pack_version=manifest.version,
                    definition_id=definition.definition_id,
                    handler_id=definition.handler_id,
                    handler_version=definition.handler_version,
                    definition=definition,
                )
                for manifest, definition in mechanics.values()
            ),
            key=lambda item: (item.pack_id, item.definition_id),
        )
    )
    schemas = tuple(
        sorted(
            (schema for manifest in manifests for schema in manifest.component_schemas),
            key=lambda item: (item.schema_id, item.schema_version),
        )
    )
    capabilities = tuple(sorted(spec.capabilities, key=lambda item: item.capability_id))
    spec_digest = specification_hash(spec)
    compiled = CompiledEnvironment(
        schema_version=spec.schema_version,
        environment_id=spec.environment_id,
        specification_hash=spec_digest,
        constitution_digest="0" * 64,
        time_policy=TimePolicy(
            logical_time_unit=spec.logical_time_unit,
            logical_quantum=spec.logical_quantum,
        ),
        selected_packs=tuple((item.pack_id, item.version) for item in selected),
        capabilities=capabilities,
        rules=rules,
        applicability_index=applicability,
        mechanic_fingerprints=fingerprints,
        component_schemas=schemas,
        switch_config=switches,
        diagnostics=(),
    )
    return compiled.model_copy(update={"constitution_digest": constitution_hash(compiled)})


def constitution_hash(compiled: CompiledEnvironment) -> str:
    return digest(compiled.model_dump(mode="json", exclude={"constitution_digest"}))


def _canonical_spec(spec: EnvironmentSpec) -> dict[str, Any]:
    payload = spec.model_dump(mode="json")
    # Array-position visibility pointers are semantic. Do not normalize away
    # the order of an array when an indexed visibility rule depends on it.
    indexed = {
        path.split("/")[1]
        for path in spec.visibility.hidden_fields
        if len(path.split("/")) > 2 and path.split("/")[2].isdigit()
    }
    sort_keys = {
        "selected_packs": ("pack_id", "version"),
        "capabilities": ("capability_id",),
        "laws": ("law_id",),
        "entity_schemas": ("type_id", "schema_version"),
        "initial_entities": ("entity_id",),
        "initial_resources": ("resource_id",),
        "initial_relations": ("relation_id",),
    }
    for field, keys in sort_keys.items():
        if field not in indexed:
            payload[field] = sorted(
                payload[field], key=lambda item: tuple(item[key] for key in keys)
            )
    return payload


def _diag(
    severity: CompileSeverity,
    code: str,
    message: str,
    path: str,
    *,
    rule_id: str | None = None,
    pack_id: str | None = None,
    suggestion: str | None = None,
) -> CompileDiagnostic:
    return CompileDiagnostic(
        severity=severity,
        code=code,
        message=message,
        path=path,
        rule_id=rule_id,
        pack_id=pack_id,
        suggestion=suggestion,
    )
