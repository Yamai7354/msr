"""Bootstrap validation for references, ranges, components, and containment."""

from msr.compiler.compile import constitution_hash, specification_hash
from msr.compiler.coverage import coverage_report, plan_bootstrap
from msr.compiler.models import BootstrapPlan, CompiledEnvironment
from msr.contracts.entity import EntityRecord
from msr.contracts.environment import EnvironmentSpec
from msr.contracts.errors import ContractError
from msr.packs.models import ComponentSchema
from msr.packs.registry import PackRegistry
from msr.protocol.errors import ProtocolError
from msr.protocol.references import validate_environment_identities
from msr.store.errors import StoreError


def validate_bootstrap(
    spec: EnvironmentSpec,
    compiled: CompiledEnvironment,
    plan: BootstrapPlan,
    registry: PackRegistry,
) -> str:
    try:
        validate_environment_identities(spec)
    except ProtocolError as exc:
        raise StoreError(str(exc)) from exc
    branch_id = _single_branch(spec)
    _validate_ranges(spec)
    _validate_containment_cycles(spec)
    _validate_components(spec, compiled)
    if plan.environment_id != spec.environment_id or compiled.environment_id != spec.environment_id:
        raise StoreError("bootstrap environment identity mismatch")
    if plan.constitution_digest != compiled.constitution_digest:
        raise StoreError("bootstrap constitution digest mismatch")
    if plan.confirmed_hash != compiled.constitution_digest:
        raise StoreError("bootstrap requires the exact compiled hash")
    spec_digest = specification_hash(spec)
    if spec_digest != compiled.specification_hash or plan.specification_hash != spec_digest:
        raise StoreError("bootstrap specification hash mismatch")
    if constitution_hash(compiled) != compiled.constitution_digest:
        raise StoreError("compiled constitution content hash mismatch")
    report = coverage_report(spec, registry, plan.decisions, compiled.switch_config)
    if report.compiled != compiled or report.activation_blocked:
        raise StoreError("constitution does not match trusted compilation")
    try:
        expected = plan_bootstrap(report, plan.confirmed_hash, plan.confirmed_review_hash)
    except ContractError as exc:
        raise StoreError(str(exc)) from exc
    if expected != plan:
        raise StoreError("bootstrap plan content mismatch")
    return branch_id


def _single_branch(spec: EnvironmentSpec) -> str:
    branches = {entity.branch_id for entity in spec.initial_entities}
    if len(branches) != 1:
        raise StoreError("bootstrap requires exactly one branch")
    return next(iter(branches))


def _validate_ranges(spec: EnvironmentSpec) -> None:
    for entity in spec.initial_entities:
        for quantity in entity.quantities:
            if quantity.amount < 0:
                raise StoreError(f"invalid quantity range: {entity.entity_id}")
    for resource in spec.initial_resources:
        if resource.quantity.amount < 0:
            raise StoreError(f"invalid resource range: {resource.resource_id}")


def _validate_containment_cycles(spec: EnvironmentSpec) -> None:
    parents = {
        entity.entity_id: entity.containment.local_id if entity.containment else None
        for entity in spec.initial_entities
    }
    for entity_id in parents:
        seen: set[str] = set()
        current: str | None = entity_id
        while current is not None:
            if current in seen:
                raise StoreError(f"containment cycle: {entity_id}")
            seen.add(current)
            current = parents.get(current)


def _validate_components(spec: EnvironmentSpec, compiled: CompiledEnvironment) -> None:
    types = {(item.type_id, item.schema_version): item for item in spec.entity_schemas}
    schemas = {
        (schema.schema_id, schema.schema_version): schema for schema in compiled.component_schemas
    }
    known_entities = {item.entity_id for item in spec.initial_entities if item.kind == "instance"}
    for entity in spec.initial_entities:
        if entity.kind != "instance":
            raise StoreError(f"initial entity must be an instance: {entity.entity_id}")
        declared = types.get((entity.type_id, entity.type_schema_version))
        if declared is None:
            raise StoreError(f"unknown entity type: {entity.type_id}")
        component_ids = tuple(component.schema_id for component in entity.components)
        if set(component_ids) != set(declared.component_ids):
            raise StoreError(f"component set mismatch: {entity.entity_id}")
        for component in entity.components:
            schema = schemas.get((component.schema_id, component.schema_version))
            if schema is None:
                raise StoreError(f"unknown component schema: {component.schema_id}")
            _validate_component_values(entity, component.values, schema, known_entities)


def _validate_component_values(
    entity: EntityRecord,
    values: dict[str, str | int | bool],
    schema: ComponentSchema,
    known_entities: set[str],
) -> None:
    expected = {field.name: field for field in schema.fields}
    if set(values) != set(expected):
        raise StoreError(f"component field mismatch: {entity.entity_id}")
    for name, field in expected.items():
        if not field.accepts(values[name], known_entities):
            kind = "reference" if field.value_type == "entity_ref" else "range"
            raise StoreError(f"invalid component {kind}: {entity.entity_id}.{name}")
