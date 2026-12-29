"""MSR-007 SQLite store and atomic bootstrap checks."""

import json
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from msr.compiler import compile_constitution, coverage_report, plan_bootstrap
from msr.contracts import EnvironmentSpec, parse_contract
from msr.packs import PackRegistry
from msr.store import SqliteStore, StoreError

CONTRACTS = Path("examples/contracts")
PACKS = Path("examples/packs")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def trusted_transfer(**_kwargs: object) -> str:
    return "trusted"


def registry() -> PackRegistry:
    packs = PackRegistry()
    packs.register_manifest(load_json(PACKS / "resource.json"))
    packs.register_handler("handler.resource.transfer", "1.0.0", trusted_transfer)
    return packs


def environment() -> dict:
    return load_json(CONTRACTS / "environment.json")


def prepared(payload: dict | None = None):
    spec_payload = payload or environment()
    spec = parse_contract(EnvironmentSpec, spec_payload)
    compiled = compile_constitution(spec, registry()).compiled
    assert compiled is not None
    report = coverage_report(spec, registry())
    plan = plan_bootstrap(report, compiled.constitution_digest, report.review.review_hash)
    return spec, compiled, plan


def retarget(payload: dict, world_id: str) -> dict:
    cloned = deepcopy(payload)
    cloned["environment_id"] = world_id
    for entity in cloned["initial_entities"]:
        entity["world_id"] = world_id
        if entity["containment"] is not None:
            entity["containment"]["world_id"] = world_id
        if entity["ownership"] is not None:
            entity["ownership"]["world_id"] = world_id
    for resource in cloned["initial_resources"]:
        resource["owner"]["world_id"] = world_id
    for relation in cloned["initial_relations"]:
        relation["source"]["world_id"] = world_id
        relation["target"]["world_id"] = world_id
    return cloned


def test_bootstrap_persists_canonical_state() -> None:
    with TemporaryDirectory() as folder:
        store = SqliteStore(Path(folder) / "world.sqlite")
        try:
            spec, compiled, plan = prepared()
            snapshot = store.bootstrap(spec, compiled, plan, registry=registry())
            assert snapshot.revision == 0
            assert snapshot.constitution_digest == compiled.constitution_digest
            assert {entity.entity_id for entity in snapshot.entities} == {
                "place.depot",
                "ent.actor.a",
            }
        finally:
            store.close()


def test_restart_preserves_canonical_state() -> None:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "world.sqlite"
        spec, compiled, plan = prepared()
        first = SqliteStore(path)
        first.bootstrap(spec, compiled, plan, registry=registry())
        first.close()
        second = SqliteStore(path)
        try:
            snapshot = second.get_world("world.agent-test", "branch.main")
            actor = second.get_entity("world.agent-test", "branch.main", "ent.actor.a")
            assert snapshot.resources[0].resource_id == "res.token"
            assert actor.containment is not None
            assert actor.containment.local_id == "place.depot"
        finally:
            second.close()


def test_two_worlds_with_same_local_ids_remain_isolated() -> None:
    with TemporaryDirectory() as folder:
        store = SqliteStore(Path(folder) / "world.sqlite")
        try:
            first = prepared(retarget(environment(), "world.alpha"))
            second = prepared(retarget(environment(), "world.beta"))
            store.bootstrap(*first, registry=registry())
            store.bootstrap(*second, registry=registry())
            alpha = store.get_entity("world.alpha", "branch.main", "ent.actor.a")
            beta = store.get_entity("world.beta", "branch.main", "ent.actor.a")
            assert alpha.world_id == "world.alpha"
            assert beta.world_id == "world.beta"
        finally:
            store.close()


def test_invalid_reference_fails_atomic_bootstrap() -> None:
    payload = environment()
    payload["initial_entities"][1]["containment"]["local_id"] = "place.missing"
    with TemporaryDirectory() as folder:
        store = SqliteStore(Path(folder) / "world.sqlite")
        try:
            _spec, compiled, plan = prepared()
            broken = parse_contract(EnvironmentSpec, payload)
            with pytest.raises(StoreError, match="missing reference"):
                store.bootstrap(broken, compiled, plan, registry=registry())
            with pytest.raises(StoreError, match="unknown world"):
                store.get_world("world.agent-test", "branch.main")
        finally:
            store.close()


def test_invalid_range_fails_atomic_bootstrap() -> None:
    payload = environment()
    payload["initial_resources"][0]["quantity"]["amount"] = -1
    with TemporaryDirectory() as folder:
        store = SqliteStore(Path(folder) / "world.sqlite")
        try:
            spec = parse_contract(EnvironmentSpec, payload)
            compiled = compile_constitution(environment(), registry()).compiled
            assert compiled is not None
            report = coverage_report(environment(), registry())
            plan = plan_bootstrap(report, compiled.constitution_digest, report.review.review_hash)
            with pytest.raises(StoreError, match="invalid resource range"):
                store.bootstrap(spec, compiled, plan, registry=registry())
            with pytest.raises(StoreError, match="unknown world"):
                store.get_world("world.agent-test", "branch.main")
        finally:
            store.close()


def test_containment_cycle_fails_atomic_bootstrap() -> None:
    payload = environment()
    payload["initial_entities"][0]["containment"] = {
        "world_id": "world.agent-test",
        "local_id": "ent.actor.a",
        "pointer": None,
    }
    with TemporaryDirectory() as folder:
        store = SqliteStore(Path(folder) / "world.sqlite")
        try:
            spec = parse_contract(EnvironmentSpec, payload)
            compiled = compile_constitution(environment(), registry()).compiled
            assert compiled is not None
            report = coverage_report(environment(), registry())
            plan = plan_bootstrap(report, compiled.constitution_digest, report.review.review_hash)
            with pytest.raises(StoreError, match="containment cycle"):
                store.bootstrap(spec, compiled, plan, registry=registry())
            with pytest.raises(StoreError, match="unknown world"):
                store.get_world("world.agent-test", "branch.main")
        finally:
            store.close()
