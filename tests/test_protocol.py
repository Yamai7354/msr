"""MSR-003 protocol acceptance checks."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from msr.contracts import ContractError, EnvironmentSpec, parse_contract
from msr.protocol import (
    LogicalTime,
    ModuleManifest,
    NamedRng,
    ProtocolError,
    SwitchConfig,
    advance,
    deterministic_id,
    digest,
    require_core_invariants,
    require_quantity_unit,
    validate_environment_identities,
    validate_switch_config,
)

CONTRACTS = Path("examples/contracts")
SWITCHES = Path("examples/protocol/switches.json")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_digest_stable_across_processes() -> None:
    path = CONTRACTS / "environment.json"
    local = digest(load_json(path))
    completed = subprocess.run(
        [sys.executable, "-m", "msr.protocol.digest_cli", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    assert completed.stdout.strip() == local
    assert digest(load_json(path)) == local


def test_canonical_digest_rejects_floats() -> None:
    with pytest.raises(ProtocolError, match="float"):
        digest({"rate": 1.5})


def test_invalid_units_are_rejected() -> None:
    with pytest.raises((ProtocolError, ValidationError), match="invalid time unit"):
        LogicalTime(unit="minute", quantum=1, instant=0)
    with pytest.raises(ProtocolError, match="invalid quantity unit"):
        require_quantity_unit("furlong")

    payload = load_json(CONTRACTS / "environment.json")
    payload["logical_time_unit"] = "minute"
    spec = parse_contract(EnvironmentSpec, payload)
    with pytest.raises(ProtocolError, match="invalid time unit"):
        validate_environment_identities(spec)


def test_duplicate_identities_are_rejected() -> None:
    payload = load_json(CONTRACTS / "environment.json")
    payload["initial_entities"].append(payload["initial_entities"][0])
    spec = parse_contract(EnvironmentSpec, payload)
    with pytest.raises(ProtocolError, match="duplicate entity identity"):
        validate_environment_identities(spec)


def test_missing_references_are_rejected() -> None:
    payload = load_json(CONTRACTS / "environment.json")
    payload["initial_entities"] = [
        entity for entity in payload["initial_entities"] if entity["entity_id"] != "place.depot"
    ]
    spec = parse_contract(EnvironmentSpec, payload)
    with pytest.raises(ProtocolError, match="missing reference"):
        validate_environment_identities(spec)


def test_example_environment_identities_are_valid() -> None:
    spec = parse_contract(EnvironmentSpec, load_json(CONTRACTS / "environment.json"))
    validate_environment_identities(spec)


def test_logical_time_advances_by_quantum() -> None:
    start = LogicalTime(unit="tick", quantum=1, instant=0)
    assert advance(start, 3).instant == 3
    with pytest.raises(ProtocolError, match="backwards"):
        advance(start, -1)


def test_deterministic_id_and_rng_are_stable() -> None:
    first = deterministic_id(
        kind="evt",
        world_id="world.agent-test",
        branch_id="branch.main",
        causal_id="req.claim.1",
        sequence=1,
        handler_id="handler.resource.transfer",
        handler_version="1.0.0",
    )
    second = deterministic_id(
        kind="evt",
        world_id="world.agent-test",
        branch_id="branch.main",
        causal_id="req.claim.1",
        sequence=1,
        handler_id="handler.resource.transfer",
        handler_version="1.0.0",
    )
    assert first == second

    rng_a = NamedRng(101, "resource.transfer")
    rng_b = NamedRng(101, "resource.transfer")
    assert [rng_a.next_u64() for _ in range(3)] == [rng_b.next_u64() for _ in range(3)]


def _load_switches() -> tuple[tuple[ModuleManifest, ...], SwitchConfig]:
    payload = load_json(SWITCHES)
    manifests = tuple(parse_contract(ModuleManifest, item) for item in payload["manifests"])
    config = parse_contract(SwitchConfig, payload["config"])
    return manifests, config


def test_supported_switch_modes_validate() -> None:
    manifests, config = _load_switches()
    validate_switch_config(manifests, config)
    for mode in ("disabled", "shadow", "deterministic", "active"):
        manifest = ModuleManifest(
            schema_version="1.0.0",
            module_id="mod.probe",
            version="1.0.0",
            supported_modes=(mode,),
        )
        switch_config = parse_contract(
            SwitchConfig,
            {
                "schema_version": "1.0.0",
                "config_id": "switch.probe",
                "version": "1.0.0",
                "world_id": "world.agent-test",
                "branch_id": "branch.main",
                "switches": [{"module_id": "mod.probe", "mode": mode}],
                "disabled_invariants": [],
            },
        )
        validate_switch_config((manifest,), switch_config)


def test_unsupported_mode_is_blocked() -> None:
    manifests, _config = _load_switches()
    parsed = parse_contract(
        SwitchConfig,
        {
            "schema_version": "1.0.0",
            "config_id": "switch.bad-mode",
            "version": "1.0.0",
            "world_id": "world.agent-test",
            "branch_id": "branch.main",
            "switches": [
                {"module_id": "mod.resource", "mode": "active"},
                {"module_id": "mod.trace", "mode": "shadow"},
            ],
            "disabled_invariants": [],
        },
    )
    with pytest.raises(ProtocolError, match="unsupported mode"):
        validate_switch_config(manifests, parsed)


def test_missing_dependency_and_incompatibility_are_blocked() -> None:
    manifests, _config = _load_switches()
    missing = parse_contract(
        SwitchConfig,
        {
            "schema_version": "1.0.0",
            "config_id": "switch.missing",
            "version": "1.0.0",
            "world_id": "world.agent-test",
            "branch_id": "branch.main",
            "switches": [
                {"module_id": "mod.resource", "mode": "disabled"},
                {"module_id": "mod.trace", "mode": "shadow"},
            ],
            "disabled_invariants": [],
        },
    )
    with pytest.raises(ProtocolError, match="missing dependency"):
        validate_switch_config(manifests, missing)

    conflict_manifests = (
        ModuleManifest(
            schema_version="1.0.0",
            module_id="mod.alpha",
            version="1.0.0",
            supported_modes=("deterministic",),
            incompatibilities=("mod.beta",),
        ),
        ModuleManifest(
            schema_version="1.0.0",
            module_id="mod.beta",
            version="1.0.0",
            supported_modes=("deterministic",),
        ),
    )
    conflict = parse_contract(
        SwitchConfig,
        {
            "schema_version": "1.0.0",
            "config_id": "switch.conflict",
            "version": "1.0.0",
            "world_id": "world.agent-test",
            "branch_id": "branch.main",
            "switches": [
                {"module_id": "mod.alpha", "mode": "deterministic"},
                {"module_id": "mod.beta", "mode": "deterministic"},
            ],
            "disabled_invariants": [],
        },
    )
    with pytest.raises(ProtocolError, match="incompatible switches"):
        validate_switch_config(conflict_manifests, conflict)


def test_core_invariants_cannot_be_disabled() -> None:
    with pytest.raises(ProtocolError, match="non-disableable"):
        require_core_invariants(["commit_gate"])
    with pytest.raises(ContractError, match="non-disableable"):
        parse_contract(
            SwitchConfig,
            {
                "schema_version": "1.0.0",
                "config_id": "switch.bad",
                "version": "1.0.0",
                "world_id": "world.agent-test",
                "branch_id": "branch.main",
                "switches": [],
                "disabled_invariants": ["identity", "authority"],
            },
        )
