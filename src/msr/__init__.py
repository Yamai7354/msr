"""Modular Simulation Runtime.

Typed contracts, protocol rules, packs, the compiler, coverage,
bootstrap plans, and the canonical store are available.
The staged action gateway is available; atomic action commits are not implemented.
"""

from msr.contracts import (
    ActionReceipt,
    ActionRequest,
    EntityRecord,
    EnvironmentSpec,
    HostGrant,
    LawDefinition,
    ObservationEnvelope,
    WorldEvent,
    parse_action_request,
    parse_host_grant,
)

__version__ = "0.6.0"

__all__ = [
    "ActionReceipt",
    "ActionRequest",
    "EntityRecord",
    "EnvironmentSpec",
    "HostGrant",
    "LawDefinition",
    "ObservationEnvelope",
    "WorldEvent",
    "__version__",
    "parse_action_request",
    "parse_host_grant",
]
