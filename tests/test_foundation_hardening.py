"""Regression evidence for the owner-authorized MSR-001-007 foundation gate."""

import json
import sqlite3
from copy import deepcopy
from pathlib import Path

import pytest

from msr.compiler import compile_constitution, coverage_report, plan_bootstrap
from msr.compiler.compile import constitution_hash
from msr.compiler.coverage import build_review
from msr.compiler.models import BootstrapPlan, CompiledEnvironment
from msr.contracts import EnvironmentSpec, parse_contract
from msr.contracts.errors import ContractError
from msr.packs import PackRegistry
from msr.protocol.switches import SwitchConfig
from msr.store import SqliteStore, StoreError


def environment():
    return json.loads(Path("examples/contracts/environment.json").read_text())


def manifest():
    return json.loads(Path("examples/packs/resource.json").read_text())


def registry(*packs):
    result = PackRegistry()
    for pack in packs or (manifest(),):
        result.register_manifest(pack)
        for definition in pack["definitions"]:
            result.register_handler(
                definition["handler_id"], definition["handler_version"], lambda: None
            )
    return result


def prepare(payload=None, decisions=()):
    spec = parse_contract(EnvironmentSpec, payload if payload is not None else environment())
    report = coverage_report(spec, registry(), decisions)
    assert report.compiled is not None and report.review is not None
    return (
        spec,
        report.compiled,
        plan_bootstrap(report, report.compiled.constitution_digest, report.review.review_hash),
    )


def decision(key, kind, status, value=None):
    return dict(
        schema_version="1.0.0",
        key=key,
        kind=kind,
        status=status,
        value=value,
        origin="audit",
        confidence=100,
        edited_revision=0,
    )


def codes(result):
    return {item.code for item in result.diagnostics}


@pytest.mark.parametrize(
    ("change", "code"),
    [
        (
            lambda x: x["capabilities"].append(
                dict(capability_id="unknown.magic", status="conditional", condition="law.magic")
            ),
            "unsupported_capability",
        ),
        (
            lambda x: x["capabilities"][0].update(status="conditional", condition="law.unknown"),
            "unsupported_condition",
        ),
        (
            lambda x: x["capabilities"].append(deepcopy(x["capabilities"][0])),
            "conflicting_capability",
        ),
        (
            lambda x: x["laws"][0].update(exclusions=[x["laws"][0]["law_id"]]),
            "conflicting_exclusion",
        ),
        (
            lambda x: x["laws"][0]["predicates"].update(min_amount="not a number"),
            "invalid_predicate_type",
        ),
        (lambda x: x["laws"][0]["predicates"].update(min_amount=True), "invalid_predicate_type"),
        (lambda x: x["laws"][0]["parameters"].update(unknown="magic"), "unsupported_parameter"),
        (lambda x: x.update(laws=[]), "missing_law"),
        (
            lambda x: x["entity_schemas"].append(deepcopy(x["entity_schemas"][0])),
            "invalid_identity",
        ),
        (
            lambda x: x["entity_schemas"].append(
                dict(type_id="type.unknown", schema_version="1.0.0", component_ids=["comp.unknown"])
            ),
            "unknown_component_schema",
        ),
    ],
)
def test_invalid_constitutions_block(change, code):
    payload = environment()
    change(payload)
    result = compile_constitution(payload, registry())
    assert result.compiled is None
    assert code in codes(result)


def test_complete_compiled_law_is_retained():
    payload = environment()
    original = compile_constitution(payload, registry()).compiled
    payload["laws"][0]["predicates"]["min_amount"] = 100
    result = compile_constitution(payload, registry()).compiled
    assert original is not None and result is not None
    assert original.rules != result.rules
    assert result.rules[0].predicates == {"min_amount": 100}
    assert result.rules[0].parameters == {"unit": "unit.item"}
    assert result.rules[0].kind == "physical_prohibition"
    assert result.constitution_digest == constitution_hash(result)


def test_duplicate_mechanic_not_last_write_wins():
    first = manifest()
    second = deepcopy(first)
    second["pack_id"] = "pack.z"
    second["definitions"][0]["handler_id"] = "handler.z"
    payload = environment()
    payload["selected_packs"].append(dict(pack_id="pack.z", version="1.0.0"))
    payload["laws"][0]["handler_id"] = "handler.z"
    result = compile_constitution(payload, registry(first, second))
    assert result.compiled is None and "duplicate_mechanic" in codes(result)


def switch(
    mode="deterministic", world="world.agent-test", branch="branch.main", module="pack.resource"
):
    return parse_contract(
        SwitchConfig,
        dict(
            schema_version="1.0.0",
            config_id="switch.test",
            version="1.0.0",
            world_id=world,
            branch_id=branch,
            switches=[dict(module_id=module, mode=mode)],
        ),
    )


@pytest.mark.parametrize(
    ("config", "code"),
    [
        (switch("shadow"), "shadow_pack"),
        (switch(world="world.other"), "invalid_switch_scope"),
        (switch(branch="branch.other"), "invalid_switch_scope"),
        (switch(module="pack.unknown"), "unknown_switch"),
    ],
)
def test_switch_scope_and_canonical_availability(config, code):
    pack = manifest()
    pack["supported_modes"].append("shadow")
    result = compile_constitution(environment(), registry(pack), config)
    assert result.compiled is None and code in codes(result)


def test_explicit_switch_config_is_preserved():
    config = switch()
    result = compile_constitution(environment(), registry(), config)
    assert result.compiled is not None
    assert result.compiled.switch_config == config
    assert constitution_hash(result.compiled) == result.compiled.constitution_digest


@pytest.mark.parametrize(
    ("item", "code"),
    [
        (decision("magic", "mandatory_mechanic", "explicit", "magic"), "unknown_mandatory"),
        (decision("magic", "mandatory_mechanic", "discoverable"), "unknown_mandatory"),
        (decision("law.resource.nonnegative", "rule", "excluded"), "excluded_present_rule"),
    ],
)
def test_coverage_reconciles_decisions(item, code):
    report = coverage_report(environment(), registry(), [item])
    assert report.activation_blocked and code in codes(report)


def test_stale_review_confirmation_rejected():
    first = coverage_report(
        environment(),
        registry(),
        [decision("description.weather", "optional_descriptive", "explicit", "sunny")],
    )
    second = coverage_report(
        environment(),
        registry(),
        [decision("description.weather", "optional_descriptive", "explicit", "rainy")],
    )
    assert first.compiled.constitution_digest == second.compiled.constitution_digest
    with pytest.raises(ContractError, match="exact review hash"):
        plan_bootstrap(second, first.compiled.constitution_digest, first.review.review_hash)


@pytest.mark.parametrize("field", ["rules", "time_policy", "applicability_index"])
def test_validated_tampered_constitution_rejected(field):
    spec, compiled, plan = prepare()
    payload = compiled.model_dump(mode="json")
    payload[field] = (
        [] if field != "time_policy" else dict(logical_time_unit="tick", logical_quantum=999)
    )
    tampered = parse_contract(CompiledEnvironment, payload)
    store = SqliteStore(":memory:")
    try:
        with pytest.raises(StoreError, match="content hash mismatch"):
            store.bootstrap(spec, tampered, plan, registry=registry())
        with pytest.raises(StoreError, match="unknown world"):
            store.get_world(spec.environment_id, "branch.main")
    finally:
        store.close()


def test_rehashed_tamper_rejected_by_trusted_recompile():
    spec, compiled, plan = prepare()
    changed = compiled.model_copy(update={"rules": (), "applicability_index": ()})
    changed = changed.model_copy(update={"constitution_digest": constitution_hash(changed)})
    review = build_review(changed, ())
    forged = plan.model_copy(
        update={
            "constitution_digest": changed.constitution_digest,
            "confirmed_hash": changed.constitution_digest,
            "review_hash": review.review_hash,
            "confirmed_review_hash": review.review_hash,
        }
    )
    store = SqliteStore(":memory:")
    try:
        with pytest.raises(StoreError, match="trusted compilation"):
            store.bootstrap(spec, changed, forged, registry=registry())
    finally:
        store.close()


@pytest.mark.parametrize(("field", "value"), [("review_hash", "0" * 64), ("selected_packs", [])])
def test_tampered_plan_rejected(field, value):
    spec, compiled, plan = prepare()
    payload = plan.model_dump(mode="json")
    payload[field] = value
    store = SqliteStore(":memory:")
    try:
        with pytest.raises(StoreError, match="plan content mismatch"):
            store.bootstrap(
                spec, compiled, parse_contract(BootstrapPlan, payload), registry=registry()
            )
    finally:
        store.close()


def test_unknown_component_entity_reference_rejected():
    payload = environment()
    payload["initial_entities"][1]["components"][0]["values"]["place_id"] = "place.unknown"
    spec, compiled, plan = prepare(payload)
    store = SqliteStore(":memory:")
    try:
        with pytest.raises(StoreError, match="invalid component reference"):
            store.bootstrap(spec, compiled, plan, registry=registry())
    finally:
        store.close()


def test_restart_recovers_spec_constitution_review(tmp_path):
    spec, compiled, plan = prepare(
        decisions=[decision("description.weather", "optional_descriptive", "explicit", "sunny")]
    )
    path = tmp_path / "restart.sqlite"
    store = SqliteStore(path)
    store.bootstrap(spec, compiled, plan, registry=registry())
    store.close()
    store = SqliteStore(path)
    try:
        assert store.get_specification(spec.environment_id, compiled.specification_hash) == spec
        assert store.get_constitution(spec.environment_id, compiled.constitution_digest) == compiled
        assert store.get_bootstrap_plan(spec.environment_id, "branch.main") == plan
    finally:
        store.close()


def test_late_fault_rolls_back_all_eight_tables_and_retry_succeeds():
    spec, compiled, plan = prepare()
    store = SqliteStore(":memory:")
    try:
        store._connection.execute(
            "CREATE TRIGGER reject_resource BEFORE INSERT ON resources "
            "BEGIN SELECT RAISE(ABORT, 'injected audit failure'); END"
        )
        with pytest.raises(sqlite3.IntegrityError, match="injected audit failure"):
            store.bootstrap(spec, compiled, plan, registry=registry())
        tables = (
            "worlds",
            "constitutions",
            "specifications",
            "bootstrap_reviews",
            "entities",
            "components",
            "resources",
            "relations",
        )
        assert all(
            store._connection.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
            for table in tables
        )
        store._connection.execute("DROP TRIGGER reject_resource")
        assert store.bootstrap(spec, compiled, plan, registry=registry()).revision == 0
    finally:
        store.close()


def test_supported_conditional_capability_references_typed_law():
    payload = environment()
    law = payload["laws"][0]
    law["permitted_effects"] = ["condition"]
    payload["capabilities"][0].update(status="conditional", condition=law["law_id"])
    report = coverage_report(
        payload, registry(), [decision("resource.transfer", "mandatory_mechanic", "discoverable")]
    )
    assert not report.activation_blocked
    assert report.compiled.capabilities[0].condition == law["law_id"]


def test_excluded_disabled_capability_is_not_confused_with_installed_mechanic():
    payload = environment()
    payload["capabilities"][0]["status"] = "disabled"
    report = coverage_report(
        payload, registry(), [decision("resource.transfer", "mandatory_mechanic", "excluded")]
    )
    assert not report.activation_blocked
    assert report.compiled.capabilities[0].status == "disabled"


def test_manifest_return_values_cannot_mutate_registry():
    reg = registry()
    returned = reg.get_manifest("pack.resource", "1.0.0")
    returned.definitions[0].supported_predicates["min_amount"] = "string"
    compiled = compile_constitution(environment(), reg).compiled
    assert compiled is not None
    assert compiled.mechanic_fingerprints[0].definition.supported_predicates == {
        "min_amount": "integer"
    }


@pytest.mark.parametrize("mode", ["disabled", "shadow"])
def test_inactive_pack_remains_pinned_when_constitution_disables_its_capability(mode):
    payload = environment()
    payload["capabilities"][0]["status"] = "disabled"
    pack = manifest()
    pack["supported_modes"].append("shadow")
    result = compile_constitution(payload, registry(pack), switch(mode))
    assert result.compiled is not None
    assert result.compiled.switch_config.switches[0].mode == mode
    assert result.compiled.capabilities[0].status == "disabled"


def test_indexed_visibility_changes_spec_identity_if_laws_reordered():
    payload = environment()
    original = payload["laws"][0]
    original["permitted_overrides"] = ["law.resource.depot"]
    extra = deepcopy(original)
    extra.update(
        law_id="law.resource.depot",
        scope_kind="entity",
        scope_id="place.depot",
        permitted_overrides=[],
        permitted_effects=["condition"],
    )
    payload["laws"].append(extra)
    first = compile_constitution(payload, registry()).compiled
    payload["laws"].reverse()
    second = compile_constitution(payload, registry()).compiled
    assert first is not None and second is not None
    assert first.specification_hash != second.specification_hash
