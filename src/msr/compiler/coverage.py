"""Coverage report, review hash, and hash-confirmed bootstrap plan."""

from collections.abc import Mapping, Sequence
from typing import Any

from msr.compiler.compile import compile_constitution, constitution_hash
from msr.compiler.models import (
    BootstrapPlan,
    CompiledEnvironment,
    CompileDiagnostic,
    CoverageReport,
    ReviewContract,
)
from msr.contracts.draft import DraftDecision
from msr.contracts.environment import EnvironmentSpec
from msr.contracts.errors import ContractError
from msr.contracts.parse import parse_contract
from msr.packs.registry import PackRegistry
from msr.protocol.canonical import digest
from msr.protocol.switches import SwitchConfig

BLOCKING_STATUSES = frozenset({"delegated", "unresolved"})


def coverage_report(
    payload: EnvironmentSpec | Mapping[str, Any],
    registry: PackRegistry,
    decisions: Sequence[DraftDecision | Mapping[str, Any]] = (),
    switches: SwitchConfig | None = None,
) -> CoverageReport:
    parsed_decisions, decision_errors = _parse_decisions(decisions)
    compiled_result = compile_constitution(payload, registry, switches)
    diagnostics = list(compiled_result.diagnostics)
    diagnostics.extend(decision_errors)

    excluded = tuple(sorted(item.key for item in parsed_decisions if item.status == "excluded"))
    optional_unknowns = tuple(
        sorted(
            item.key
            for item in parsed_decisions
            if item.kind == "optional_descriptive" and item.status in BLOCKING_STATUSES
        )
    )
    genre_text = tuple(
        sorted(
            str(item.value)
            for item in parsed_decisions
            if item.kind == "genre" and isinstance(item.value, str) and item.value
        )
    )

    if compiled_result.compiled is not None:
        diagnostics.extend(_decision_diagnostics(compiled_result.compiled, parsed_decisions))

    blockers = tuple(item for item in diagnostics if item.severity == "error")
    compiled = compiled_result.compiled if not blockers else None
    review = None
    if compiled is not None:
        review = build_review(compiled, parsed_decisions)
    return CoverageReport(
        compiled=compiled,
        review=review,
        diagnostics=tuple(diagnostics),
        excluded_keys=excluded,
        optional_unknowns=optional_unknowns,
        genre_text=genre_text,
        implied_mechanics=(),
        activation_blocked=bool(blockers),
        decisions=parsed_decisions,
    )


def build_review(
    compiled: CompiledEnvironment,
    decisions: Sequence[DraftDecision],
) -> ReviewContract:
    ordered = tuple(sorted(decisions, key=lambda item: item.key))
    draft_hash = digest([item.model_dump(mode="json") for item in ordered])
    review_hash = digest(
        {
            "constitution_digest": compiled.constitution_digest,
            "specification_hash": compiled.specification_hash,
            "draft_hash": draft_hash,
        }
    )
    return ReviewContract(
        specification_hash=compiled.specification_hash,
        constitution_digest=compiled.constitution_digest,
        draft_hash=draft_hash,
        review_hash=review_hash,
    )


def plan_bootstrap(
    report: CoverageReport,
    confirmed_hash: str,
    confirmed_review_hash: str,
) -> BootstrapPlan:
    if report.compiled is None or report.review is None or report.activation_blocked:
        raise ContractError("bootstrap requires a successful coverage report")
    if confirmed_hash != report.compiled.constitution_digest:
        raise ContractError("bootstrap requires the exact compiled hash")
    compiled = report.compiled
    if constitution_hash(compiled) != compiled.constitution_digest:
        raise ContractError("compiled constitution content hash mismatch")
    if report.review != build_review(compiled, report.decisions):
        raise ContractError("review content hash mismatch")
    if confirmed_review_hash != report.review.review_hash:
        raise ContractError("bootstrap requires the exact review hash")
    if _decision_diagnostics(compiled, report.decisions):
        raise ContractError("bootstrap has unresolved decisions")
    return BootstrapPlan(
        environment_id=compiled.environment_id,
        specification_hash=compiled.specification_hash,
        constitution_digest=compiled.constitution_digest,
        review_hash=report.review.review_hash,
        selected_packs=compiled.selected_packs,
        confirmed_hash=confirmed_hash,
        confirmed_review_hash=confirmed_review_hash,
        decisions=report.decisions,
    )


def _parse_decisions(
    decisions: Sequence[DraftDecision | Mapping[str, Any]],
) -> tuple[tuple[DraftDecision, ...], list[CompileDiagnostic]]:
    parsed: list[DraftDecision] = []
    diagnostics: list[CompileDiagnostic] = []
    seen: set[str] = set()
    for index, item in enumerate(decisions):
        try:
            decision = parse_contract(
                DraftDecision,
                item.model_dump(mode="json") if isinstance(item, DraftDecision) else item,
            )
        except ContractError as exc:
            diagnostics.append(
                CompileDiagnostic(
                    severity="error",
                    code="invalid_decision",
                    message=str(exc),
                    path=f"/decisions/{index}",
                )
            )
            continue
        if decision.key in seen:
            diagnostics.append(
                CompileDiagnostic(
                    severity="error",
                    code="duplicate_decision",
                    message=f"duplicate decision: {decision.key}",
                    path=f"/decisions/{decision.key}",
                )
            )
        seen.add(decision.key)
        parsed.append(decision)
    return tuple(parsed), diagnostics


def _decision_diagnostics(
    compiled: CompiledEnvironment, decisions: Sequence[DraftDecision]
) -> list[CompileDiagnostic]:
    diagnostics = []
    capabilities = {item.capability_id: item.status for item in compiled.capabilities}
    laws = {item.law_id for item in compiled.rules}
    seen = set()
    for item in decisions:
        code = None
        if item.key in seen:
            code = "duplicate_decision"
        elif item.kind == "mandatory_mechanic":
            enabled = capabilities.get(item.key) in {"enabled", "conditional"}
            if item.status == "excluded":
                if enabled:
                    code = "excluded_enabled_mechanic"
            elif item.status == "delegated":
                code = "delegated_mechanic"
            elif item.status == "unresolved" or not enabled:
                code = "unknown_mandatory"
        elif item.kind == "rule":
            if item.status == "excluded" and item.key in laws:
                code = "excluded_present_rule"
            elif item.status != "excluded" and (
                item.status in BLOCKING_STATUSES or item.key not in laws
            ):
                code = "unknown_rule"
        seen.add(item.key)
        if code is not None:
            diagnostics.append(
                CompileDiagnostic(
                    severity="error",
                    code=code,
                    message=f"unresolved or contradictory decision: {item.key}",
                    path=f"/decisions/{item.key}",
                )
            )
    return diagnostics
