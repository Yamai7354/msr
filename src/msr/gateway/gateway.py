"""Validate and stage an action without any canonical writes."""

from collections.abc import Mapping
from typing import Any

from msr.compiler.compile import compile_constitution
from msr.compiler.models import CompiledEnvironment, CompiledRule
from msr.contracts.action import ActionRequest
from msr.contracts.entity import EntityRecord
from msr.contracts.errors import ContractError
from msr.contracts.grant import HostGrant
from msr.contracts.parse import parse_action_request, parse_contract
from msr.gateway.models import (
    ActionStageResult,
    EffectPlan,
    ExecutionInput,
    ResolutionContext,
    StagedAction,
    StageStatus,
    TraceEntry,
)
from msr.packs.models import MechanicDefinition, ValueType
from msr.packs.registry import PackRegistry
from msr.protocol.canonical import digest
from msr.store.errors import StoreError
from msr.store.interface import CanonicalStore
from msr.store.models import WorldSnapshot


class _Denial(Exception):
    def __init__(self, code: str, detail: str, status: StageStatus = "rejected") -> None:
        super().__init__(detail)
        self.code = code
        self.status = status


class ActionGateway:
    """Trusted host entry point. Grants must originate outside the request."""

    def __init__(self, store: CanonicalStore, registry: PackRegistry) -> None:
        self._store = store
        self._registry = registry

    def stage(
        self, payload: ActionRequest | Mapping[str, Any], *, grant: HostGrant
    ) -> ActionStageResult:
        trace: list[TraceEntry] = []
        try:
            try:
                data = (
                    payload.model_dump(mode="json")
                    if isinstance(payload, ActionRequest)
                    else payload
                )
                request = parse_action_request(data)
            except ContractError as exc:
                raise _Denial("invalid_request", str(exc)) from exc
            if not isinstance(grant, HostGrant):
                raise _Denial("invalid_grant", "host must supply a typed HostGrant separately")
            try:
                grant = parse_contract(HostGrant, grant.model_dump(mode="json"))
            except ContractError as exc:
                raise _Denial("invalid_grant", str(exc)) from exc
            _authorize(request, grant)
            trace.append(TraceEntry(code="host_scope_valid"))
            try:
                snapshot = self._store.get_world(request.world_id, request.branch_id)
                compiled = self._store.get_constitution(
                    request.world_id, snapshot.constitution_digest
                )
                spec = self._store.get_specification(request.world_id, snapshot.specification_hash)
            except StoreError as exc:
                raise _Denial("world_unavailable", str(exc), "unsupported") from exc
            if snapshot.world_id != request.world_id or snapshot.branch_id != request.branch_id:
                raise _Denial(
                    "snapshot_scope_mismatch", "store returned a different world or branch"
                )
            if (
                request.expected_revision != snapshot.revision
                or request.constitution_hash != snapshot.constitution_digest
            ):
                raise _Denial("stale_proposal", "revision or constitution mismatch", "stale")
            if (
                compiled.switch_config.world_id != snapshot.world_id
                or compiled.switch_config.branch_id != snapshot.branch_id
            ):
                raise _Denial(
                    "compiled_scope_mismatch",
                    "compiled switch scope does not match world",
                    "unsupported",
                )
            trace.append(TraceEntry(code="snapshot_version_valid"))
            entities, participants = _participants(request, snapshot)
            if request.causal_refs:
                raise _Denial(
                    "causal_refs_unavailable",
                    "canonical event lookup is not implemented",
                    "unsupported",
                )
            fingerprints = [
                item
                for item in compiled.mechanic_fingerprints
                if item.definition_id == request.action_type and item.definition.kind == "action"
            ]
            if len(fingerprints) != 1:
                raise _Denial("unknown_action", "no unique pinned action mechanic", "unsupported")
            fingerprint = fingerprints[0]
            definition = fingerprint.definition
            modes = {item.module_id: item.mode for item in compiled.switch_config.switches}
            capabilities = {item.capability_id: item for item in compiled.capabilities}
            required = set(definition.required_capabilities) | {request.action_type}
            for key in sorted(required):
                capability = capabilities.get(key)
                if capability is None:
                    raise _Denial("unknown_capability", key, "unsupported")
                if capability.status == "disabled":
                    raise _Denial("disabled_capability", key)
            if modes.get(fingerprint.pack_id) != "deterministic":
                raise _Denial(
                    "inactive_or_unrecorded_mode",
                    "canonical staging requires deterministic mode",
                    "unsupported",
                )
            handler = self._registry.get_handler(
                fingerprint.handler_id, fingerprint.handler_version
            )
            if handler is None:
                raise _Denial("missing_handler", fingerprint.handler_id, "unsupported")
            fresh = compile_constitution(spec, self._registry, compiled.switch_config)
            if fresh.compiled != compiled:
                raise _Denial(
                    "registry_mismatch",
                    "trusted compilation differs from pinned constitution: "
                    + ", ".join(item.code for item in fresh.diagnostics),
                    "unsupported",
                )
            _validate_params(request, definition, entities)
            applicable = _select_rules(compiled, request, participants, entities, trace)
            for key in sorted(required):
                capability = capabilities[key]
                if capability.status == "conditional" and capability.condition not in {
                    law.law_id for law in applicable
                }:
                    raise _Denial("condition_not_applicable", key)
            context = ResolutionContext(
                request=ExecutionInput(
                    request_id=request.request_id,
                    actor_id=request.actor_id,
                    target_ids=request.target_ids,
                    action_type=request.action_type,
                    params=request.params,
                ),
                snapshot=snapshot,
                rules=applicable,
                seed=spec.seed,
                handler_id=handler.handler_id,
                handler_version=handler.version,
            )
            for law in applicable:
                if law.handler_id != handler.handler_id or law.handler_version != handler.version:
                    raise _Denial("law_handler_mismatch", law.law_id, "unsupported")
                if len(law.permitted_effects) != 1:
                    raise _Denial("ambiguous_law_effect", law.law_id, "unsupported")
                if law.predicates:
                    if handler.evaluate_rule is None:
                        raise _Denial("missing_rule_evaluator", law.law_id, "unsupported")
                    try:
                        matches = handler.evaluate_rule(
                            context.model_copy(deep=True), law.model_copy(deep=True)
                        )
                    except ContractError as exc:
                        raise _Denial("predicate_rejected", str(exc)) from exc
                    if type(matches) is not bool:
                        raise _Denial("invalid_predicate_result", law.law_id, "unsupported")
                else:
                    matches = True
                effect = law.permitted_effects[0]
                denied = (effect == "prohibit" and matches) or (
                    effect in {"permit", "condition"} and not matches
                )
                if law.kind == "unavailable_mechanic" and matches:
                    trace.append(TraceEntry(code="law_unavailable", rule_id=law.law_id))
                    raise _Denial("law_unavailable", law.law_id, "unsupported")
                trace.append(
                    TraceEntry(
                        code="law_denied" if denied else "law_passed",
                        rule_id=law.law_id,
                        detail=f"predicate_match={matches}; effect={effect}",
                    )
                )
                if denied:
                    raise _Denial("law_rejected", law.law_id)
            try:
                proposed = handler.function(context.model_copy(deep=True))
            except ContractError as exc:
                raise _Denial("resolver_rejected", str(exc)) from exc
            if not isinstance(proposed, EffectPlan):
                raise _Denial("invalid_effect_plan", "resolver did not return an EffectPlan")
            try:
                plan = parse_contract(EffectPlan, proposed.model_dump(mode="json"))
            except ContractError as exc:
                raise _Denial("invalid_effect_plan", str(exc)) from exc
            _validate_effects(plan, request, definition, compiled, entities)
            trace.append(TraceEntry(code="staged_effects_valid"))
            return ActionStageResult(
                status="staged",
                trace=tuple(trace),
                staged=StagedAction(
                    request=request,
                    request_hash=digest(request),
                    snapshot_hash=digest(snapshot),
                    caller_id=grant.principal_id,
                    constitution_hash=compiled.constitution_digest,
                    pre_revision=snapshot.revision,
                    laws_applied=tuple(law.law_id for law in applicable),
                    effect_plan=plan,
                ),
            )
        except _Denial as exc:
            trace.append(TraceEntry(code=exc.code, detail=str(exc)))
            return ActionStageResult(status=exc.status, trace=tuple(trace))


def _authorize(request: ActionRequest, grant: HostGrant) -> None:
    if grant.world_id != request.world_id or grant.branch_id != request.branch_id:
        raise _Denial("grant_scope_mismatch", "grant is bound to another world or branch")
    if grant.role != "actor" or grant.bound_actor_id != request.actor_id:
        raise _Denial("unauthorized_actor", "actor grant must bind exactly the requested actor")
    if request.action_type not in grant.action_scope or not set(request.target_ids).issubset(
        grant.target_scope
    ):
        raise _Denial("unauthorized_scope", "action or target outside grant")
    if len(set(request.target_ids)) != len(request.target_ids):
        raise _Denial("duplicate_target", "duplicate target identity")


def _participants(
    request: ActionRequest, snapshot: WorldSnapshot
) -> tuple[dict[str, EntityRecord], set[str]]:
    entities = {entity.entity_id: entity for entity in snapshot.entities}
    resources = {resource.resource_id: resource for resource in snapshot.resources}
    if len(entities) != len(snapshot.entities) or len(resources) != len(snapshot.resources):
        raise _Denial("ambiguous_snapshot", "duplicate canonical identities", "unsupported")
    for entity in entities.values():
        if entity.world_id != snapshot.world_id or entity.branch_id != snapshot.branch_id:
            raise _Denial(
                "snapshot_scope_mismatch", "entity crosses world or branch", "unsupported"
            )
    actor = entities.get(request.actor_id)
    if actor is None or actor.kind != "instance" or actor.lifecycle != "active":
        raise _Denial("invalid_actor", request.actor_id)
    participants = {request.actor_id}
    for target in request.target_ids:
        if target in entities and target in resources:
            raise _Denial("ambiguous_target", target)
        if target in entities:
            entity = entities[target]
            if entity.kind != "instance" or entity.lifecycle not in {"active", "contained"}:
                raise _Denial("invalid_target", target)
            participants.add(target)
        elif target in resources:
            owner = resources[target].owner
            if (
                owner.world_id != snapshot.world_id
                or owner.local_id not in entities
                or entities[owner.local_id].lifecycle not in {"active", "contained"}
            ):
                raise _Denial("invalid_resource_owner", target, "unsupported")
            participants.add(owner.local_id)
        else:
            raise _Denial("unknown_target", target)
    return entities, participants


def _ancestors(entity_id: str, entities: dict[str, EntityRecord]) -> set[str]:
    seen = {entity_id}
    ref = entities[entity_id].containment
    while ref is not None:
        if (
            ref.local_id in seen
            or ref.local_id not in entities
            or ref.world_id != entities[entity_id].world_id
        ):
            raise _Denial("invalid_containment", entity_id, "unsupported")
        seen.add(ref.local_id)
        ref = entities[ref.local_id].containment
    return seen


def _scope_members(law: CompiledRule, entities: dict[str, EntityRecord]) -> set[str]:
    if law.scope_kind == "world":
        return set(entities)
    if law.scope_kind == "entity":
        return {law.scope_id} if law.scope_id in entities else set()
    if law.scope_kind == "region":
        if law.scope_id not in entities:
            raise _Denial("unknown_scope", law.law_id, "unsupported")
        return {eid for eid in entities if law.scope_id in _ancestors(eid, entities)}
    if law.scope_kind == "property":
        return {
            eid
            for eid, entity in entities.items()
            if any(comp.schema_id == law.scope_id for comp in entity.components)
        }
    raise _Denial("unknown_scope", law.law_id, "unsupported")


def _select_rules(
    compiled: CompiledEnvironment,
    request: ActionRequest,
    participants: set[str],
    entities: dict[str, EntityRecord],
    trace: list[TraceEntry],
) -> tuple[CompiledRule, ...]:
    by_id = {law.law_id: law for law in compiled.rules}
    matches: dict[str, CompiledRule] = {}
    scopes: dict[str, set[str]] = {}
    for entry in compiled.applicability_index:
        if entry.selector_kind != "action" or entry.selector_id != request.action_type:
            continue
        law = by_id[entry.law_id]
        members = _scope_members(law, entities)
        if members & participants:
            matches[law.law_id] = law
            scopes[law.law_id] = members
            trace.append(TraceEntry(code="law_matched", rule_id=law.law_id))
    if not matches:
        raise _Denial("no_applicable_law", request.action_type, "unsupported")
    # Hard constraints remain in force. An explicitly authorized, proven narrower
    # gameplay override can replace a broader gameplay policy only for the same
    # participating entities; it cannot waive a constraint on another participant.
    skipped: set[str] = set()
    for broad in matches.values():
        if broad.kind != "gameplay_policy":
            continue
        for key in broad.permitted_overrides:
            narrow = matches.get(key)
            if (
                narrow is not None
                and narrow.specificity > broad.specificity
                and scopes[key] <= scopes[broad.law_id]
                and (scopes[broad.law_id] & participants) <= scopes[key]
            ):
                skipped.add(broad.law_id)
                trace.append(TraceEntry(code="law_overridden", rule_id=broad.law_id, detail=key))
                break
    effective = {key: law for key, law in matches.items() if key not in skipped}
    ordered: list[CompiledRule] = []
    done: set[str] = set()
    visiting: set[str] = set()

    def visit(key: str) -> None:
        if key in done:
            return
        if key not in effective or key in visiting:
            raise _Denial("unavailable_law_dependency", key, "unsupported")
        visiting.add(key)
        for dep in sorted(effective[key].dependencies):
            visit(dep)
        visiting.remove(key)
        done.add(key)
        ordered.append(effective[key])

    for key in effective:
        visit(key)
    return tuple(ordered)


def _value_valid(value: object, kind: ValueType, references: set[str]) -> bool:
    if kind == "entity_ref":
        return isinstance(value, str) and value in references
    return type(value) is {"string": str, "integer": int, "boolean": bool}[kind]


def _validate_params(
    request: ActionRequest, definition: MechanicDefinition, entities: dict[str, EntityRecord]
) -> None:
    if set(request.params) != set(definition.action_parameters):
        raise _Denial("invalid_action_parameters", "unknown or missing action parameters")
    allowed_refs = {request.actor_id, *request.target_ids} & set(entities)
    for name, kind in definition.action_parameters.items():
        if not _value_valid(request.params[name], kind, allowed_refs):
            raise _Denial("invalid_action_parameter", name)


def _validate_effects(
    plan: EffectPlan,
    request: ActionRequest,
    definition: MechanicDefinition,
    compiled: CompiledEnvironment,
    entities: dict[str, EntityRecord],
) -> None:
    allowed = {(item.schema_id, item.field) for item in definition.allowed_writes}
    schemas = {(item.schema_id, item.schema_version): item for item in compiled.component_schemas}
    target_ids = {request.actor_id, *request.target_ids} & set(entities)
    live_refs = {
        key
        for key in target_ids
        if entities[key].kind == "instance" and entities[key].lifecycle in {"active", "contained"}
    }
    seen = set()
    for write in plan.component_writes:
        key = (write.entity_id, write.schema_id, write.field)
        if key in seen:
            raise _Denial("duplicate_effect_write", str(key))
        seen.add(key)
        if write.entity_id not in live_refs or (write.schema_id, write.field) not in allowed:
            raise _Denial("forbidden_component_write", str(key))
        entity = entities[write.entity_id]
        component = next(
            (item for item in entity.components if item.schema_id == write.schema_id), None
        )
        if component is None or write.field not in component.values:
            raise _Denial("unknown_component_field", str(key))
        schema = schemas.get((component.schema_id, component.schema_version))
        field = (
            next((item for item in schema.fields if item.name == write.field), None)
            if schema
            else None
        )
        if field is None or not field.accepts(write.value, live_refs):
            raise _Denial("invalid_component_value", str(key))
