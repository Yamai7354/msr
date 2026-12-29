"""Host-bound staged action gateway (MSR-008)."""

from msr.gateway.gateway import ActionGateway
from msr.gateway.models import (
    ActionStageResult,
    ComponentWrite,
    EffectPlan,
    PublicActionOutcome,
    ResolutionContext,
    StagedAction,
)

__all__ = [
    "ActionGateway",
    "ActionStageResult",
    "ComponentWrite",
    "EffectPlan",
    "PublicActionOutcome",
    "ResolutionContext",
    "StagedAction",
]
