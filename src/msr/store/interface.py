"""Storage interface for canonical world state."""

from typing import Protocol

from msr.compiler.models import BootstrapPlan, CompiledEnvironment
from msr.contracts.entity import EntityRecord
from msr.contracts.environment import EnvironmentSpec
from msr.packs.registry import PackRegistry
from msr.store.models import WorldSnapshot


class CanonicalStore(Protocol):
    def bootstrap(
        self,
        spec: EnvironmentSpec,
        compiled: CompiledEnvironment,
        plan: BootstrapPlan,
        *,
        registry: PackRegistry,
    ) -> WorldSnapshot: ...

    def get_world(self, world_id: str, branch_id: str) -> WorldSnapshot: ...

    def get_entity(self, world_id: str, branch_id: str, entity_id: str) -> EntityRecord: ...

    def get_specification(self, world_id: str, spec_hash: str) -> EnvironmentSpec: ...

    def get_constitution(self, world_id: str, compiled_hash: str) -> CompiledEnvironment: ...

    def get_bootstrap_plan(self, world_id: str, branch_id: str) -> BootstrapPlan: ...

    def close(self) -> None: ...
