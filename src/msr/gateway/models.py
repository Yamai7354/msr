"""Host-only staging contracts; these records never claim committed effects."""

from typing import Literal

from pydantic import model_validator

from msr.compiler.models import CompiledRule
from msr.contracts.action import ActionRequest
from msr.contracts.base import ContentHash, Identifier, NonNegativeInt, StrictModel
from msr.protocol.canonical import digest
from msr.protocol.rng import NamedRng
from msr.store.models import WorldSnapshot

StageStatus = Literal["staged", "rejected", "stale", "unsupported"]


class ComponentWrite(StrictModel):
    entity_id: Identifier
    schema_id: Identifier
    field: Identifier
    value: str | int | bool


class EffectPlan(StrictModel):
    """Only existing component writes are executable at this ticket boundary."""

    component_writes: tuple[ComponentWrite, ...] = ()


class ExecutionInput(StrictModel):
    request_id: Identifier
    actor_id: Identifier
    target_ids: tuple[Identifier, ...]
    action_type: Identifier
    params: dict[str, str | int | bool]


class ResolutionContext(StrictModel):
    request: ExecutionInput
    snapshot: WorldSnapshot
    rules: tuple[CompiledRule, ...]
    seed: NonNegativeInt
    handler_id: Identifier
    handler_version: str

    def rng_stream(self, name: str) -> NamedRng:
        if not name:
            raise ValueError("RNG stream name is required")
        stream = digest(
            {
                "name": name,
                "world": self.snapshot.world_id,
                "branch": self.snapshot.branch_id,
                "revision": self.snapshot.revision,
                "constitution": self.snapshot.constitution_digest,
                "request": self.request.model_dump(mode="json"),
                "handler_id": self.handler_id,
                "handler_version": self.handler_version,
            }
        )
        return NamedRng(self.seed, stream)


class TraceEntry(StrictModel):
    code: Identifier
    rule_id: Identifier | None = None
    detail: str = ""


class StagedAction(StrictModel):
    request: ActionRequest
    request_hash: ContentHash
    snapshot_hash: ContentHash
    caller_id: Identifier
    constitution_hash: ContentHash
    pre_revision: NonNegativeInt
    laws_applied: tuple[Identifier, ...]
    effect_plan: EffectPlan


class PublicActionOutcome(StrictModel):
    status: StageStatus
    reason: str


class ActionStageResult(StrictModel):
    """Trusted host result. Send only public_view() to an actor/client."""

    status: StageStatus
    trace: tuple[TraceEntry, ...]
    staged: StagedAction | None = None

    @model_validator(mode="after")
    def result_matches_stage(self) -> "ActionStageResult":
        if (self.status == "staged") != (self.staged is not None):
            raise ValueError("only staged outcomes may contain a plan")
        return self

    def public_view(self) -> PublicActionOutcome:
        reasons = {
            "staged": "Action staged; no effects committed.",
            "rejected": "Action rejected.",
            "stale": "Action proposal is stale.",
            "unsupported": "Action unavailable.",
        }
        return PublicActionOutcome(status=self.status, reason=reasons[self.status])
