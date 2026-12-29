"""Trusted pack registry. Handlers are registered callables, never player text."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from msr.contracts.base import PackRef
from msr.contracts.parse import parse_contract
from msr.packs.models import (
    FORBIDDEN_PAYLOAD_KEYS,
    ComponentSchema,
    MechanicDefinition,
    PackManifest,
)
from msr.protocol.errors import ProtocolError
from msr.protocol.switches import SwitchConfig

Handler = Callable[..., object]


@dataclass(frozen=True)
class RegisteredHandler:
    handler_id: str
    version: str
    function: Handler
    evaluate_rule: Handler | None = None


@dataclass(frozen=True)
class PackDiagnostic:
    severity: str
    code: str
    message: str
    pack_id: str | None = None


class PackRegistry:
    def __init__(self) -> None:
        self._packs: dict[tuple[str, str], PackManifest] = {}
        self._handlers: dict[tuple[str, str], RegisteredHandler] = {}

    def register_manifest(self, payload: Mapping[str, Any] | PackManifest) -> PackManifest:
        if isinstance(payload, Mapping):
            _reject_player_code(payload)
            manifest = parse_contract(PackManifest, payload)
        else:
            manifest = PackManifest.model_validate_json(payload.model_dump_json())
        key = (manifest.pack_id, manifest.version)
        if key in self._packs:
            raise ProtocolError(f"duplicate pack version: {manifest.pack_id}@{manifest.version}")
        self._packs[key] = manifest
        return manifest.model_copy(deep=True)

    def get_manifest(self, pack_id: str, version: str) -> PackManifest | None:
        manifest = self._packs.get((pack_id, version))
        return manifest.model_copy(deep=True) if manifest is not None else None

    def register_handler(
        self,
        handler_id: str,
        version: str,
        function: Handler,
        *,
        evaluate_rule: Handler | None = None,
    ) -> None:
        if not callable(function) or isinstance(function, str | bytes):
            raise ProtocolError("handler must be trusted callable code")
        if evaluate_rule is not None and not callable(evaluate_rule):
            raise ProtocolError("law evaluator must be trusted callable code")
        key = (handler_id, version)
        if key in self._handlers:
            raise ProtocolError(f"duplicate handler: {handler_id}@{version}")
        self._handlers[key] = RegisteredHandler(handler_id, version, function, evaluate_rule)

    def get_handler(self, handler_id: str, version: str) -> RegisteredHandler | None:
        return self._handlers.get((handler_id, version))

    def resolve(
        self,
        selected: tuple[PackRef, ...] | list[PackRef],
        switches: SwitchConfig | None = None,
    ) -> tuple[PackDiagnostic, ...]:
        diagnostics: list[PackDiagnostic] = []
        manifests: list[PackManifest] = []
        seen_handlers: dict[str, str] = {}
        seen_mechanics: set[str] = set()
        selected_ids = {pin.pack_id for pin in selected}
        if len(selected_ids) != len(selected):
            diagnostics.append(PackDiagnostic("error", "duplicate_pack", "duplicate selected pack"))
        if switches is not None:
            for switch in switches.switches:
                if switch.module_id not in selected_ids:
                    diagnostics.append(
                        PackDiagnostic(
                            "error", "unknown_switch", f"unknown switch: {switch.module_id}"
                        )
                    )
        seen_schemas: dict[str, ComponentSchema] = {}

        for pin in selected:
            manifest = self._packs.get((pin.pack_id, pin.version))
            if manifest is None:
                if any(pack_id == pin.pack_id for pack_id, _version in self._packs):
                    diagnostics.append(
                        PackDiagnostic(
                            "error",
                            "unsupported_version",
                            f"unsupported version: {pin.pack_id}@{pin.version}",
                            pin.pack_id,
                        )
                    )
                else:
                    diagnostics.append(
                        PackDiagnostic(
                            "error",
                            "missing_pack",
                            f"missing pack: {pin.pack_id}@{pin.version}",
                            pin.pack_id,
                        )
                    )
                continue
            mode_problem = _mode_problem(manifest, switches)
            if mode_problem is not None:
                diagnostics.append(mode_problem)
                if mode_problem.code == "unsupported_mode":
                    continue
            manifests.append(manifest)

        diagnostics.extend(_dependency_diagnostics(manifests))

        for manifest in manifests:
            for schema in manifest.component_schemas:
                prior = seen_schemas.get(schema.schema_id)
                if prior is not None and prior != schema:
                    diagnostics.append(
                        PackDiagnostic(
                            "error",
                            "incompatible_schema",
                            f"incompatible component schema: {schema.schema_id}",
                            manifest.pack_id,
                        )
                    )
                else:
                    seen_schemas[schema.schema_id] = schema
            for definition in manifest.definitions:
                key = definition.definition_id
                if key in seen_mechanics:
                    diagnostics.append(
                        PackDiagnostic(
                            "error",
                            "duplicate_mechanic",
                            f"duplicate mechanic: {definition.definition_id}",
                            manifest.pack_id,
                        )
                    )
                seen_mechanics.add(key)
                diagnostics.extend(
                    _handler_diagnostics(self._handlers, seen_handlers, manifest, definition)
                )
        return tuple(diagnostics)


def _reject_player_code(payload: Mapping[str, Any]) -> None:
    found = sorted(FORBIDDEN_PAYLOAD_KEYS.intersection(payload))
    if found:
        raise ProtocolError("player-provided executable code is rejected: " + ", ".join(found))


def _mode_problem(manifest: PackManifest, switches: SwitchConfig | None) -> PackDiagnostic | None:
    selected = {switch.module_id: switch.mode for switch in switches.switches} if switches else {}
    mode = selected.get(manifest.pack_id, "deterministic" if switches is None else None)
    if mode is None:
        return PackDiagnostic(
            "error", "missing_switch", f"missing mode: {manifest.pack_id}", manifest.pack_id
        )
    if mode not in manifest.supported_modes:
        return PackDiagnostic(
            "error",
            "unsupported_mode",
            f"unsupported mode {mode} for {manifest.pack_id}",
            manifest.pack_id,
        )
    if mode == "disabled":
        return PackDiagnostic(
            "error",
            "disabled_pack",
            f"disabled pack cannot supply mechanics: {manifest.pack_id}",
            manifest.pack_id,
        )
    if mode == "shadow":
        return PackDiagnostic(
            "error",
            "shadow_pack",
            f"shadow pack cannot supply canonical mechanics: {manifest.pack_id}",
            manifest.pack_id,
        )
    return None


def _dependency_diagnostics(manifests: list[PackManifest]) -> list[PackDiagnostic]:
    available = {(manifest.pack_id, manifest.version) for manifest in manifests}
    diagnostics: list[PackDiagnostic] = []
    graph = {
        manifest.pack_id: tuple(item.pack_id for item in manifest.dependencies)
        for manifest in manifests
    }
    for manifest in manifests:
        for dependency in manifest.dependencies:
            if (dependency.pack_id, dependency.version) not in available:
                diagnostics.append(
                    PackDiagnostic(
                        "error",
                        "missing_dependency",
                        f"missing dependency: {manifest.pack_id} requires "
                        f"{dependency.pack_id}@{dependency.version}",
                        manifest.pack_id,
                    )
                )
    visiting: set[str] = set()
    visited: set[str] = set()

    def walk(pack_id: str, trail: tuple[str, ...]) -> None:
        if pack_id in visiting:
            diagnostics.append(
                PackDiagnostic(
                    "error",
                    "dependency_cycle",
                    "pack dependency cycle: " + " -> ".join((*trail, pack_id)),
                    pack_id,
                )
            )
            return
        if pack_id in visited:
            return
        visiting.add(pack_id)
        for child in graph.get(pack_id, ()):
            walk(child, (*trail, pack_id))
        visiting.remove(pack_id)
        visited.add(pack_id)

    for pack_id in graph:
        walk(pack_id, ())
    return diagnostics


def _handler_diagnostics(
    handlers: dict[tuple[str, str], RegisteredHandler],
    seen: dict[str, str],
    manifest: PackManifest,
    definition: MechanicDefinition,
) -> list[PackDiagnostic]:
    owner = seen.get(definition.handler_id)
    if owner is not None and owner != manifest.pack_id:
        return [
            PackDiagnostic(
                "error",
                "duplicate_handler",
                f"duplicate handler: {definition.handler_id}",
                manifest.pack_id,
            )
        ]
    seen[definition.handler_id] = manifest.pack_id
    registered = handlers.get((definition.handler_id, definition.handler_version))
    if registered is None:
        return [
            PackDiagnostic(
                "error",
                "missing_handler",
                f"missing handler: {definition.handler_id}@{definition.handler_version}",
                manifest.pack_id,
            )
        ]
    return []
