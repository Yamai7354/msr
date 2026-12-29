"""Portable versioned feature-switch manifests and host-owned config."""

from typing import Literal

from pydantic import model_validator

from msr.contracts.base import Identifier, NonEmptyStr, SchemaVersion, StrictModel
from msr.protocol.canonical import digest
from msr.protocol.errors import ProtocolError
from msr.protocol.invariants import require_core_invariants

SwitchMode = Literal["disabled", "shadow", "deterministic", "active"]


class ModuleManifest(StrictModel):
    schema_version: SchemaVersion
    module_id: Identifier
    version: NonEmptyStr
    supported_modes: tuple[SwitchMode, ...]
    dependencies: tuple[Identifier, ...] = ()
    incompatibilities: tuple[Identifier, ...] = ()
    required_capabilities: tuple[Identifier, ...] = ()

    @model_validator(mode="after")
    def modes_must_be_declared(self) -> "ModuleManifest":
        if not self.supported_modes:
            raise ValueError("supported_modes is required")
        if len(set(self.supported_modes)) != len(self.supported_modes):
            raise ValueError("supported_modes must be unique")
        return self


class ModuleSwitch(StrictModel):
    module_id: Identifier
    mode: SwitchMode


class SwitchConfig(StrictModel):
    schema_version: SchemaVersion
    config_id: Identifier
    version: NonEmptyStr
    world_id: Identifier
    branch_id: Identifier
    switches: tuple[ModuleSwitch, ...]
    disabled_invariants: tuple[str, ...] = ()

    @model_validator(mode="after")
    def invariants_stay_on(self) -> "SwitchConfig":
        require_core_invariants(self.disabled_invariants)
        ids = [item.module_id for item in self.switches]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate module switch")
        return self

    def digest(self) -> str:
        return digest(self)


def validate_switch_config(
    manifests: tuple[ModuleManifest, ...] | list[ModuleManifest],
    config: SwitchConfig,
) -> None:
    by_id = {manifest.module_id: manifest for manifest in manifests}
    if len(by_id) != len(tuple(manifests)):
        raise ProtocolError("duplicate module manifest")

    selected = {switch.module_id: switch.mode for switch in config.switches}
    for module_id, mode in selected.items():
        manifest = by_id.get(module_id)
        if manifest is None:
            raise ProtocolError(f"missing module manifest: {module_id}")
        if mode not in manifest.supported_modes:
            raise ProtocolError(f"unsupported mode {mode} for {module_id}")

    enabled = {module_id for module_id, mode in selected.items() if mode != "disabled"}
    for module_id in enabled:
        manifest = by_id[module_id]
        for dependency in manifest.dependencies:
            if dependency not in enabled:
                raise ProtocolError(f"missing dependency: {module_id} requires {dependency}")
        for other in manifest.incompatibilities:
            if other in enabled:
                raise ProtocolError(f"incompatible switches: {module_id} and {other}")
