"""MSR-003 protocol: time, digests, identity, RNG, units, switches, invariants."""

from msr.protocol.canonical import canonical_bytes, digest
from msr.protocol.errors import ProtocolError
from msr.protocol.identity import deterministic_id, require_unique_ids
from msr.protocol.invariants import CORE_INVARIANTS, require_core_invariants
from msr.protocol.references import validate_environment_identities
from msr.protocol.rng import NamedRng
from msr.protocol.switches import (
    ModuleManifest,
    ModuleSwitch,
    SwitchConfig,
    validate_switch_config,
)
from msr.protocol.time import LogicalTime, advance
from msr.protocol.units import require_quantity_unit, require_time_unit

__all__ = [
    "CORE_INVARIANTS",
    "LogicalTime",
    "ModuleManifest",
    "ModuleSwitch",
    "NamedRng",
    "ProtocolError",
    "SwitchConfig",
    "advance",
    "canonical_bytes",
    "deterministic_id",
    "digest",
    "require_core_invariants",
    "require_quantity_unit",
    "require_time_unit",
    "require_unique_ids",
    "validate_environment_identities",
    "validate_switch_config",
]
