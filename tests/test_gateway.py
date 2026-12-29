"""MSR-008 exercises generic gateway behavior with trusted test doubles only."""

import json
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path

import pytest

from msr.compiler import coverage_report, plan_bootstrap
from msr.contracts import EnvironmentSpec, HostGrant, parse_contract
from msr.contracts.errors import ContractError
from msr.gateway import ActionGateway, ComponentWrite, EffectPlan
from msr.packs import PackRegistry
from msr.store import SqliteStore

ACTION = "fixture.flag"
ACTOR = "ent.actor.a"
PLACE = "place.depot"
HANDLER = "handler.fixture.flag"
LAW = "law.fixture.nonnegative"


def payloads():
    spec = json.loads(Path("examples/contracts/environment.json").read_text())
    pack = json.loads(Path("examples/packs/resource.json").read_text())
    spec["capabilities"][0]["capability_id"] = ACTION
    spec["laws"][0].update(law_id=LAW, selector_id=ACTION, handler_id=HANDLER, parameters={})
    spec["entity_schemas"][0]["component_ids"].append("comp.fixture")
    spec["initial_entities"][1]["components"].append(
        dict(schema_id="comp.fixture", schema_version="1.0.0", values={"flag": False, "count": 0})
    )
    pack["component_schemas"].append(
        dict(
            schema_id="comp.fixture",
            schema_version="1.0.0",
            fields=[
                dict(name="flag", value_type="boolean"),
                dict(name="count", value_type="integer"),
            ],
        )
    )
    pack["definitions"][0].update(
        definition_id=ACTION,
        required_capabilities=[ACTION],
        handler_id=HANDLER,
        action_parameters={"amount": "integer"},
        allowed_writes=[dict(schema_id="comp.fixture", field="flag")],
    )
    return spec, pack


def evaluate(context, law):
    return context.request.params["amount"] < law.predicates["min_amount"]


def write(entity=ACTOR, field="flag", value=True):
    return ComponentWrite(entity_id=entity, schema_id="comp.fixture", field=field, value=value)


def resolve(context):
    return EffectPlan(component_writes=(write(),))


def registry(pack, resolver=resolve, evaluator=evaluate, *, register=True):
    result = PackRegistry()
    result.register_manifest(pack)
    if register:
        result.register_handler(HANDLER, "1.0.0", resolver, evaluate_rule=evaluator)
    return result


@contextmanager
def world(
    *,
    change=lambda spec, pack: None,
    resolver=resolve,
    evaluator=evaluate,
    request_change=lambda request: None,
):
    payload, pack = payloads()
    change(payload, pack)
    reg = registry(pack, resolver, evaluator)
    spec = parse_contract(EnvironmentSpec, payload)
    report = coverage_report(spec, reg)
    assert report.compiled is not None, report.diagnostics
    plan = plan_bootstrap(report, report.compiled.constitution_digest, report.review.review_hash)
    store = SqliteStore(":memory:")
    try:
        snapshot = store.bootstrap(spec, report.compiled, plan, registry=reg)
        request = json.loads(Path("examples/contracts/action_request.json").read_text())
        request.update(
            action_type=ACTION,
            constitution_hash=report.compiled.constitution_digest,
            target_ids=[PLACE],
            params={"amount": 1},
        )
        request_change(request)
        raw_grant = json.loads(Path("examples/contracts/host_grant.json").read_text())
        raw_grant.update(action_scope=[ACTION], target_scope=[PLACE])
        grant = parse_contract(HostGrant, raw_grant)
        yield store, reg, pack, request, grant, snapshot
    finally:
        store.close()


def assert_unchanged(store, snapshot):
    assert store.get_world(snapshot.world_id, snapshot.branch_id) == snapshot
    assert (
        store.get_entity(snapshot.world_id, snapshot.branch_id, ACTOR).components[1].values["flag"]
        is False
    )


def test_staging_is_repeatable_and_never_commits():
    with world() as (store, reg, _, request, grant, snapshot):
        gate = ActionGateway(store, reg)
        first = gate.stage(request, grant=grant)
        second = gate.stage(request, grant=grant)
        assert first == second
        assert first.status == "staged" and first.staged is not None
        assert first.staged.effect_plan.component_writes == (write(),)
        assert first.staged.pre_revision == 0
        assert first.staged.laws_applied == (LAW,)
        assert first.staged.caller_id == grant.principal_id
        assert "no effects committed" in first.public_view().reason
        assert_unchanged(store, snapshot)


@pytest.mark.parametrize(
    ("change", "code", "status"),
    [
        (lambda r: r.update(host_grant={"role": "author"}), "invalid_request", "rejected"),
        (lambda r: r.update(actor_id="ent.other"), "unauthorized_actor", "rejected"),
        (lambda r: r.update(target_ids=["ent.other"]), "unauthorized_scope", "rejected"),
        (lambda r: r.update(branch_id="branch.other"), "grant_scope_mismatch", "rejected"),
        (lambda r: r.update(world_id="world.other"), "grant_scope_mismatch", "rejected"),
        (lambda r: r.update(action_type="unknown.action"), "unauthorized_scope", "rejected"),
        (lambda r: r.update(target_ids=[PLACE, PLACE]), "duplicate_target", "rejected"),
        (lambda r: r.update(expected_revision=1), "stale_proposal", "stale"),
        (lambda r: r.update(constitution_hash="0" * 64), "stale_proposal", "stale"),
        (lambda r: r.update(params={"amount": True}), "invalid_action_parameter", "rejected"),
        (
            lambda r: r.update(params={"amount": 1, "extra": 1}),
            "invalid_action_parameters",
            "rejected",
        ),
        (lambda r: r.update(params={}), "invalid_action_parameters", "rejected"),
        (lambda r: r.update(causal_refs=["evt.unknown"]), "causal_refs_unavailable", "unsupported"),
        (lambda r: r.update(params={"amount": -1}), "law_rejected", "rejected"),
    ],
)
def test_action_admission_and_redaction(change, code, status):
    calls = []

    def resolver(context):
        calls.append(context)
        return resolve(context)

    with world(resolver=resolver) as (store, reg, _, request, grant, snapshot):
        change(request)
        result = ActionGateway(store, reg).stage(request, grant=grant)
        assert result.status == status and result.staged is None
        assert result.trace[-1].code == code
        assert not calls
        public = result.public_view().model_dump_json()
        assert code not in public and LAW not in public and "min_amount" not in public
        assert_unchanged(store, snapshot)


def test_separate_typed_host_grant_and_author_role_required():
    with world() as (store, reg, _, request, grant, snapshot):
        gate = ActionGateway(store, reg)
        assert gate.stage(request, grant=grant.model_dump()).trace[-1].code == "invalid_grant"
        author = grant.model_copy(update={"role": "author", "bound_actor_id": None})
        assert gate.stage(request, grant=author).trace[-1].code == "unauthorized_actor"
        assert_unchanged(store, snapshot)


def test_unknown_target_even_with_host_grant():
    with world() as (store, reg, _, request, grant, snapshot):
        request["target_ids"] = ["missing.target"]
        grant = grant.model_copy(update={"target_scope": ("missing.target",)})
        result = ActionGateway(store, reg).stage(request, grant=grant)
        assert result.trace[-1].code == "unknown_target"
        assert_unchanged(store, snapshot)


def test_unknown_mechanic_even_with_host_grant():
    with world() as (store, reg, _, request, grant, snapshot):
        request["action_type"] = "unknown.action"
        grant = grant.model_copy(update={"action_scope": ("unknown.action",)})
        result = ActionGateway(store, reg).stage(request, grant=grant)
        assert result.status == "unsupported" and result.trace[-1].code == "unknown_action"
        assert_unchanged(store, snapshot)


def test_missing_handler_and_evaluator_fail_closed():
    with world() as (store, _, pack, request, grant, snapshot):
        missing = ActionGateway(store, registry(pack, register=False)).stage(request, grant=grant)
        assert missing.trace[-1].code == "missing_handler"
        no_evaluator = ActionGateway(store, registry(pack, evaluator=None)).stage(
            request, grant=grant
        )
        assert no_evaluator.trace[-1].code == "missing_rule_evaluator"
        assert_unchanged(store, snapshot)


def test_manifest_changed_under_same_version_rejected():
    with world() as (store, _, pack, request, grant, snapshot):
        pack["definitions"][0]["allowed_writes"] = []
        result = ActionGateway(store, registry(pack)).stage(request, grant=grant)
        assert result.trace[-1].code == "registry_mismatch"
        assert_unchanged(store, snapshot)


@pytest.mark.parametrize(
    ("writes", "code"),
    [
        ((write(field="count", value=1),), "forbidden_component_write"),
        ((write(entity="ent.unknown"),), "forbidden_component_write"),
        ((write(entity=PLACE),), "unknown_component_field"),
        ((write(value=1),), "invalid_component_value"),
        ((write(), write()), "duplicate_effect_write"),
    ],
)
def test_forbidden_and_invalid_effect_plans(writes, code):
    with world(resolver=lambda context: EffectPlan(component_writes=writes)) as (
        store,
        reg,
        _,
        request,
        grant,
        snapshot,
    ):
        result = ActionGateway(store, reg).stage(request, grant=grant)
        assert result.status == "rejected" and result.staged is None
        assert result.trace[-1].code == code
        assert_unchanged(store, snapshot)


def test_resolver_cannot_modify_isolated_canonical_snapshot():
    def mutating(context):
        actor = next(entity for entity in context.snapshot.entities if entity.entity_id == ACTOR)
        actor.components[1].values["flag"] = True
        context.request.params["amount"] = 999
        return resolve(context)

    with world(resolver=mutating) as (store, reg, _, request, grant, snapshot):
        result = ActionGateway(store, reg).stage(request, grant=grant)
        assert result.status == "staged"
        assert result.staged.request.params["amount"] == 1
        assert_unchanged(store, snapshot)


def test_non_plan_result_and_explicit_resolver_denial():
    def reject(context):
        raise ContractError("private condition secret")

    with world() as (store, _, pack, request, grant, snapshot):
        invalid = ActionGateway(
            store, registry(pack, resolver=lambda context: {"component_writes": []})
        ).stage(request, grant=grant)
        assert invalid.trace[-1].code == "invalid_effect_plan"
        result = ActionGateway(store, registry(pack, resolver=reject)).stage(request, grant=grant)
        assert result.trace[-1].code == "resolver_rejected"
        assert "secret" not in result.public_view().model_dump_json()
        assert_unchanged(store, snapshot)


def test_unexpected_resolver_bug_raises_without_effects():
    def broken(context):
        raise RuntimeError("unexpected trusted-code bug")

    with world(resolver=broken) as (store, reg, _, request, grant, snapshot):
        with pytest.raises(RuntimeError, match="trusted-code bug"):
            ActionGateway(store, reg).stage(request, grant=grant)
        assert_unchanged(store, snapshot)


@pytest.mark.parametrize(
    ("scope", "scope_id"), [("entity", ACTOR), ("region", PLACE), ("property", "comp.fixture")]
)
def test_scoped_rule_matches_participants(scope, scope_id):
    def change(spec, pack):
        spec["laws"][0].update(scope_kind=scope, scope_id=scope_id)

    with world(change=change) as (store, reg, _, request, grant, snapshot):
        assert ActionGateway(store, reg).stage(request, grant=grant).status == "staged"
        assert_unchanged(store, snapshot)


def test_no_applicable_law_is_not_permissive():
    def change(spec, pack):
        spec["laws"][0].update(scope_kind="entity", scope_id=PLACE)

    with world(change=change, request_change=lambda r: r.update(target_ids=[])) as (
        store,
        reg,
        _,
        request,
        grant,
        snapshot,
    ):
        result = ActionGateway(store, reg).stage(request, grant=grant)
        assert result.trace[-1].code == "no_applicable_law"
        assert_unchanged(store, snapshot)


def test_disabled_capability_never_calls_resolver():
    def change(spec, pack):
        spec["capabilities"][0]["status"] = "disabled"

    with world(change=change) as (store, reg, _, request, grant, snapshot):
        result = ActionGateway(store, reg).stage(request, grant=grant)
        assert result.trace[-1].code == "disabled_capability"
        assert_unchanged(store, snapshot)


def test_conditional_capability_requires_true_predicate():
    def change(spec, pack):
        spec["capabilities"][0].update(status="conditional", condition=LAW)
        spec["laws"][0]["permitted_effects"] = ["condition"]

    with world(change=change) as (store, reg, _, request, grant, snapshot):
        gate = ActionGateway(store, reg)
        assert gate.stage(request, grant=grant).status == "rejected"
        request["params"]["amount"] = -1
        assert gate.stage(request, grant=grant).status == "staged"
        assert_unchanged(store, snapshot)


def test_hard_constraints_survive_explicit_gameplay_override():
    def change(spec, pack):
        broad = spec["laws"][0]
        narrow = deepcopy(broad)
        narrow.update(
            law_id="law.fixture.narrow",
            scope_kind="entity",
            scope_id=ACTOR,
            kind="gameplay_policy",
            permitted_effects=["permit"],
            predicates={},
        )
        broad["permitted_overrides"] = [narrow["law_id"]]
        spec["laws"].append(narrow)

    with world(change=change) as (store, reg, _, request, grant, snapshot):
        request["params"]["amount"] = -1
        result = ActionGateway(store, reg).stage(request, grant=grant)
        assert result.trace[-1].code == "law_rejected"
        assert result.trace[-1].detail == LAW
        assert_unchanged(store, snapshot)


def test_rng_repeatable_and_intent_is_not_mechanic_input():
    samples = []

    def resolver(context):
        assert not hasattr(context.request, "intent")
        samples.append(context.rng_stream("fixture").next_u64())
        return resolve(context)

    with world(resolver=resolver) as (store, reg, _, request, grant, snapshot):
        gate = ActionGateway(store, reg)
        assert gate.stage(request, grant=grant).status == "staged"
        request["intent"] = "different descriptive prose"
        assert gate.stage(request, grant=grant).status == "staged"
        assert samples[0] == samples[1]
        assert_unchanged(store, snapshot)


@pytest.mark.parametrize(
    ("value", "status"), [(-1, "rejected"), (0, "staged"), (5, "staged"), (6, "rejected")]
)
def test_declared_numeric_bounds_checked_on_staged_writes(value, status):
    def change(spec, pack):
        pack["component_schemas"][1]["fields"][1].update(minimum=0, maximum=5)
        pack["definitions"][0]["allowed_writes"].append(
            dict(schema_id="comp.fixture", field="count")
        )

    with world(
        change=change,
        resolver=lambda context: EffectPlan(component_writes=(write(field="count", value=value),)),
    ) as (store, reg, _, request, grant, snapshot):
        result = ActionGateway(store, reg).stage(request, grant=grant)
        assert result.status == status
        if status == "rejected":
            assert result.trace[-1].code == "invalid_component_value"
        assert_unchanged(store, snapshot)


def test_bootstrap_rejects_out_of_bounds_component():
    from msr.store import StoreError

    payload, pack = payloads()
    pack["component_schemas"][1]["fields"][1].update(minimum=1, maximum=5)
    reg = registry(pack)
    spec = parse_contract(EnvironmentSpec, payload)
    report = coverage_report(spec, reg)
    assert report.compiled is not None
    plan = plan_bootstrap(report, report.compiled.constitution_digest, report.review.review_hash)
    store = SqliteStore(":memory:")
    try:
        with pytest.raises(StoreError, match="invalid component range"):
            store.bootstrap(spec, report.compiled, plan, registry=reg)
        with pytest.raises(StoreError, match="unknown world"):
            store.get_world(spec.environment_id, "branch.main")
    finally:
        store.close()


def test_law_dependency_order_precedes_specificity_order():
    seen = []

    def checker(context, law):
        seen.append(law.law_id)
        return False

    def change(spec, pack):
        narrow = deepcopy(spec["laws"][0])
        narrow.update(
            law_id="law.fixture.narrow", scope_kind="entity", scope_id=ACTOR, dependencies=[LAW]
        )
        spec["laws"].append(narrow)

    with world(change=change, evaluator=checker) as (store, reg, _, request, grant, snapshot):
        result = ActionGateway(store, reg).stage(request, grant=grant)
        assert result.status == "staged"
        assert seen == [LAW, "law.fixture.narrow"]
        assert_unchanged(store, snapshot)


def test_explicit_narrow_gameplay_override_can_replace_broader_gameplay_policy():
    def change(spec, pack):
        broad = spec["laws"][0]
        broad.update(kind="gameplay_policy", permitted_overrides=["law.fixture.narrow"])
        narrow = deepcopy(broad)
        narrow.update(
            law_id="law.fixture.narrow",
            scope_kind="entity",
            scope_id=ACTOR,
            predicates={},
            permitted_effects=["permit"],
            permitted_overrides=[],
        )
        spec["laws"].append(narrow)

    with world(
        change=change, request_change=lambda r: r.update(target_ids=[], params={"amount": -1})
    ) as (store, reg, _, request, grant, snapshot):
        result = ActionGateway(store, reg).stage(request, grant=grant)
        assert result.status == "staged"
        assert result.staged.laws_applied == ("law.fixture.narrow",)
        assert any(item.code == "law_overridden" for item in result.trace)
        assert_unchanged(store, snapshot)


def test_entity_reference_effect_must_be_in_authorized_targets():
    def change(spec, pack):
        # An existing additional entity is not within the actor grant.
        other = deepcopy(spec["initial_entities"][0])
        other["entity_id"] = "place.other"
        spec["initial_entities"].append(other)
        pack["component_schemas"][1]["fields"].append(
            dict(name="reference", value_type="entity_ref")
        )
        spec["initial_entities"][1]["components"][1]["values"]["reference"] = PLACE
        pack["definitions"][0]["allowed_writes"].append(
            dict(schema_id="comp.fixture", field="reference")
        )

    with world(
        change=change,
        resolver=lambda c: EffectPlan(
            component_writes=(write(field="reference", value="place.other"),)
        ),
    ) as (store, reg, _, request, grant, snapshot):
        result = ActionGateway(store, reg).stage(request, grant=grant)
        assert result.trace[-1].code == "invalid_component_value"
        assert_unchanged(store, snapshot)


def test_non_boolean_predicate_result_is_unsupported():
    with world(evaluator=lambda context, law: 1) as (store, reg, _, request, grant, snapshot):
        result = ActionGateway(store, reg).stage(request, grant=grant)
        assert (
            result.status == "unsupported" and result.trace[-1].code == "invalid_predicate_result"
        )
        assert_unchanged(store, snapshot)
