"""MSR-006 coverage, review hash, and bootstrap-plan checks."""

import json
from pathlib import Path

import pytest

from msr.compiler import compile_constitution, coverage_report, plan_bootstrap
from msr.contracts.errors import ContractError
from msr.packs import PackRegistry

CONTRACTS = Path("examples/contracts")
PACKS = Path("examples/packs")
COMPILER_ROOT = Path("src/msr/compiler")
LLM_MARKERS = ("openai", "anthropic", "langchain", "litellm", "transformers")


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


def decision(**overrides: object) -> dict:
    payload = load_json(CONTRACTS / "draft_decision.json")
    payload.update(overrides)
    return payload


def test_unknown_genre_text_does_not_imply_fantasy() -> None:
    report = coverage_report(environment(), registry(), [decision()])
    assert report.compiled is not None
    assert report.genre_text == ("fantasy",)
    assert report.implied_mechanics == ()
    assert report.compiled.selected_packs == (("pack.resource", "1.0.0"),)
    capability_ids = {item.capability_id for item in report.compiled.capabilities}
    assert capability_ids == {"resource.transfer"}
    assert "capability.magic" not in capability_ids


def test_intentionally_excluded_rules_are_handled() -> None:
    report = coverage_report(
        environment(),
        registry(),
        [
            decision(
                key="rule.combat",
                kind="rule",
                status="excluded",
                value="combat",
            )
        ],
    )
    assert report.activation_blocked is False
    assert report.excluded_keys == ("rule.combat",)
    assert report.compiled is not None


def test_delegated_mandatory_mechanic_blocks_activation() -> None:
    report = coverage_report(
        environment(),
        registry(),
        [
            decision(
                key="mechanic.magic",
                kind="mandatory_mechanic",
                status="delegated",
                value=None,
            )
        ],
    )
    assert report.activation_blocked is True
    assert report.compiled is None
    assert any(item.code == "delegated_mechanic" for item in report.diagnostics)


def test_unknown_mandatory_mechanic_blocks_activation() -> None:
    report = coverage_report(
        environment(),
        registry(),
        [
            decision(
                key="mechanic.magic",
                kind="mandatory_mechanic",
                status="unresolved",
                value=None,
            )
        ],
    )
    assert report.activation_blocked is True
    assert any(item.code == "unknown_mandatory" for item in report.diagnostics)


def test_optional_descriptive_unknown_does_not_block() -> None:
    report = coverage_report(
        environment(),
        registry(),
        [
            decision(
                key="description.weather",
                kind="optional_descriptive",
                status="unresolved",
                value=None,
            )
        ],
    )
    assert report.activation_blocked is False
    assert report.optional_unknowns == ("description.weather",)
    assert report.compiled is not None


def test_bootstrap_requires_exact_compiled_hash() -> None:
    report = coverage_report(environment(), registry(), [decision()])
    assert report.compiled is not None
    plan = plan_bootstrap(report, report.compiled.constitution_digest, report.review.review_hash)
    assert plan.constitution_digest == report.compiled.constitution_digest
    with pytest.raises(ContractError, match="exact compiled hash"):
        plan_bootstrap(report, "0" * 64, report.review.review_hash)


def test_review_hash_pins_compiled_constitution() -> None:
    compiled = compile_constitution(environment(), registry()).compiled
    report = coverage_report(environment(), registry(), [decision()])
    assert compiled is not None and report.review is not None
    assert report.review.constitution_digest == compiled.constitution_digest
    assert report.review.review_hash != compiled.constitution_digest


def test_consumer_api_has_no_llm_dependencies() -> None:
    for path in COMPILER_ROOT.glob("*.py"):
        text = path.read_text(encoding="utf-8").lower()
        for marker in LLM_MARKERS:
            assert marker not in text
