"""MSR-004 trusted pack registry checks."""

import json
from pathlib import Path

from msr.contracts.base import PackRef
from msr.contracts.parse import parse_contract
from msr.packs import PackRegistry
from msr.protocol.errors import ProtocolError
from msr.protocol.switches import SwitchConfig

EXAMPLES = Path("examples/packs")


def load_resource() -> dict:
    return json.loads((EXAMPLES / "resource.json").read_text(encoding="utf-8"))


def trusted_transfer(**_kwargs: object) -> str:
    return "trusted"


def registered() -> PackRegistry:
    registry = PackRegistry()
    registry.register_manifest(load_resource())
    registry.register_handler("handler.resource.transfer", "1.0.0", trusted_transfer)
    return registry


def test_pinned_pack_resolves_without_diagnostics() -> None:
    diagnostics = registered().resolve((PackRef(pack_id="pack.resource", version="1.0.0"),))
    assert diagnostics == ()


def test_missing_pack_is_blocked() -> None:
    diagnostics = registered().resolve((PackRef(pack_id="pack.missing", version="1.0.0"),))
    assert diagnostics[0].code == "missing_pack"


def test_unsupported_version_is_blocked() -> None:
    diagnostics = registered().resolve((PackRef(pack_id="pack.resource", version="9.9.9"),))
    assert diagnostics[0].code == "unsupported_version"


def test_missing_handler_is_blocked() -> None:
    registry = PackRegistry()
    registry.register_manifest(load_resource())
    diagnostics = registry.resolve((PackRef(pack_id="pack.resource", version="1.0.0"),))
    assert diagnostics[0].code == "missing_handler"


def test_duplicate_handler_is_blocked() -> None:
    registry = registered()
    other = load_resource()
    other["pack_id"] = "pack.resource.mirror"
    registry.register_manifest(other)
    diagnostics = registry.resolve(
        (
            PackRef(pack_id="pack.resource", version="1.0.0"),
            PackRef(pack_id="pack.resource.mirror", version="1.0.0"),
        )
    )
    assert any(item.code == "duplicate_handler" for item in diagnostics)


def test_incompatible_component_schema_is_blocked() -> None:
    registry = registered()
    other = load_resource()
    other["pack_id"] = "pack.resource.alt"
    other["definitions"] = []
    other["component_schemas"][0]["fields"] = [{"name": "place_id", "value_type": "integer"}]
    registry.register_manifest(other)
    diagnostics = registry.resolve(
        (
            PackRef(pack_id="pack.resource", version="1.0.0"),
            PackRef(pack_id="pack.resource.alt", version="1.0.0"),
        )
    )
    assert any(item.code == "incompatible_schema" for item in diagnostics)


def test_player_executable_code_is_rejected() -> None:
    payload = load_resource()
    payload["code"] = "print('no')"
    registry = PackRegistry()
    try:
        registry.register_manifest(payload)
    except ProtocolError as error:
        assert "player-provided executable code" in str(error)
    else:
        raise AssertionError("player code was accepted")


def test_pack_dependency_cycle_is_blocked() -> None:
    registry = PackRegistry()
    left = load_resource()
    left["definitions"] = []
    left["dependencies"] = [{"pack_id": "pack.resource.alt", "version": "1.0.0"}]
    right = load_resource()
    right["pack_id"] = "pack.resource.alt"
    right["definitions"] = []
    right["dependencies"] = [{"pack_id": "pack.resource", "version": "1.0.0"}]
    registry.register_manifest(left)
    registry.register_manifest(right)
    diagnostics = registry.resolve(
        (
            PackRef(pack_id="pack.resource", version="1.0.0"),
            PackRef(pack_id="pack.resource.alt", version="1.0.0"),
        )
    )
    assert any(item.code == "dependency_cycle" for item in diagnostics)


def test_disabled_pack_mode_is_reported() -> None:
    config = parse_contract(
        SwitchConfig,
        {
            "schema_version": "1.0.0",
            "config_id": "switch.pack",
            "version": "1.0.0",
            "world_id": "world.agent-test",
            "branch_id": "branch.main",
            "switches": [{"module_id": "pack.resource", "mode": "disabled"}],
            "disabled_invariants": [],
        },
    )
    diagnostics = registered().resolve(
        (PackRef(pack_id="pack.resource", version="1.0.0"),),
        config,
    )
    assert diagnostics[0].code == "disabled_pack"
