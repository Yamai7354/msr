"""Identity and reference checks for an environment specification."""

from msr.contracts.environment import EnvironmentSpec
from msr.protocol.errors import ProtocolError
from msr.protocol.identity import require_unique_ids
from msr.protocol.units import require_quantity_unit, require_time_unit


def validate_environment_identities(spec: EnvironmentSpec) -> None:
    require_time_unit(spec.logical_time_unit)
    entity_ids = [entity.entity_id for entity in spec.initial_entities]
    require_unique_ids(entity_ids, "entity identity")
    require_unique_ids([law.law_id for law in spec.laws], "law identity")
    require_unique_ids(
        [resource.resource_id for resource in spec.initial_resources],
        "resource identity",
    )
    require_unique_ids(
        [relation.relation_id for relation in spec.initial_relations],
        "relation identity",
    )
    require_unique_ids(
        [pack.pack_id for pack in spec.selected_packs],
        "pack reference",
    )

    require_unique_ids(
        [f"{schema.type_id}@{schema.schema_version}" for schema in spec.entity_schemas],
        "entity schema",
    )
    for schema in spec.entity_schemas:
        require_unique_ids(list(schema.component_ids), "entity schema component")
    for entity in spec.initial_entities:
        require_unique_ids([component.schema_id for component in entity.components], "component")
    known = set(entity_ids)
    for entity in spec.initial_entities:
        if entity.world_id != spec.environment_id:
            raise ProtocolError(f"entity world mismatch: {entity.entity_id}")
        for quantity in entity.quantities:
            require_quantity_unit(quantity.unit)
        for ref in (entity.containment, entity.ownership):
            if ref is None:
                continue
            if ref.world_id != spec.environment_id:
                raise ProtocolError(f"cross-world reference from {entity.entity_id}")
            if ref.local_id not in known:
                raise ProtocolError(f"missing reference: {ref.local_id}")

    for resource in spec.initial_resources:
        require_quantity_unit(resource.quantity.unit)
        if resource.owner.world_id != spec.environment_id:
            raise ProtocolError(f"cross-world resource owner: {resource.resource_id}")
        if resource.owner.local_id not in known:
            raise ProtocolError(f"missing reference: {resource.owner.local_id}")

    for relation in spec.initial_relations:
        for ref in (relation.source, relation.target):
            if ref.world_id != spec.environment_id:
                raise ProtocolError(f"cross-world relation: {relation.relation_id}")
            if ref.local_id not in known:
                raise ProtocolError(f"missing reference: {ref.local_id}")

    for law in spec.laws:
        unit = law.parameters.get("unit")
        if isinstance(unit, str):
            require_quantity_unit(unit)
