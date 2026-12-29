"""MSR-005 constitution compiler checks."""

import json
from copy import deepcopy
from pathlib import Path

from msr.compiler import compile_constitution
from msr.contracts import EnvironmentSpec, parse_contract
from msr.packs import PackRegistry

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


def codes(result) -> set[str]:
    return {item.code for item in result.diagnostics}


def test_example_environment_compiles() -> None:
    result = compile_constitution(environment(), registry())
    assert result.compiled is not None
    assert result.diagnostics == ()
    assert result.compiled.applicability_index[0].law_id == "law.resource.nonnegative"


def test_reordered_input_keeps_canonical_digest() -> None:
    original = environment()
    reordered = deepcopy(original)
    reordered["initial_entities"] = list(reversed(reordered["initial_entities"]))
    reordered["laws"] = list(reversed(reordered["laws"]))
    reordered["selected_packs"] = list(reversed(reordered["selected_packs"]))
    first = compile_constitution(original, registry())
    second = compile_constitution(reordered, registry())
    assert first.compiled is not None and second.compiled is not None
    assert first.compiled.constitution_digest == second.compiled.constitution_digest
    assert first.compiled.specification_hash == second.compiled.specification_hash


def test_missing_law_dependency_is_diagnosed() -> None:
    payload = environment()
    payload["laws"][0]["dependencies"] = ["law.missing"]
    result = compile_constitution(payload, registry())
    assert result.compiled is None
    assert "missing_dependency" in codes(result)


def test_cyclic_rules_are_diagnosed() -> None:
    payload = environment()
    first = payload["laws"][0]
    second = deepcopy(first)
    second["law_id"] = "law.resource.other"
    first["dependencies"] = ["law.resource.other"]
    second["dependencies"] = ["law.resource.nonnegative"]
    payload["laws"] = [first, second]
    result = compile_constitution(payload, registry())
    assert result.compiled is None
    assert "cyclic_rules" in codes(result)


def test_unresolved_required_decision_is_diagnosed() -> None:
    payload = environment()
    payload["unresolved_required"] = ["capability.magic"]
    result = compile_constitution(payload, registry())
    assert result.compiled is None
    assert "unresolved_required" in codes(result)


def test_conflicting_selectors_are_diagnosed() -> None:
    payload = environment()
    rival = deepcopy(payload["laws"][0])
    rival["law_id"] = "law.resource.permit"
    rival["kind"] = "gameplay_policy"
    rival["permitted_effects"] = ["permit"]
    payload["laws"].append(rival)
    result = compile_constitution(payload, registry())
    assert result.compiled is None
    assert "conflicting_selectors" in codes(result)


def test_unsupported_capability_is_diagnosed() -> None:
    payload = environment()
    payload["capabilities"].append(
        {"capability_id": "capability.combat", "status": "enabled", "condition": None}
    )
    result = compile_constitution(payload, registry())
    assert result.compiled is None
    assert "unsupported_capability" in codes(result)


def test_lawful_scoped_override_succeeds() -> None:
    payload = environment()
    payload["laws"][0]["permitted_overrides"] = ["law.resource.depot"]
    override = deepcopy(payload["laws"][0])
    override["law_id"] = "law.resource.depot"
    override["scope_kind"] = "entity"
    override["scope_id"] = "place.depot"
    override["kind"] = "gameplay_policy"
    override["permitted_effects"] = ["condition"]
    override["permitted_overrides"] = []
    payload["laws"].append(override)
    result = compile_constitution(payload, registry())
    assert result.compiled is not None
    ranks = {item.law_id: item.rank for item in result.compiled.applicability_index}
    assert ranks["law.resource.depot"] < ranks["law.resource.nonnegative"]


def test_parsed_spec_compiles() -> None:
    spec = parse_contract(EnvironmentSpec, environment())
    result = compile_constitution(spec, registry())
    assert result.compiled is not None
