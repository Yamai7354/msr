"""Supported V1 units. Unknown units fail closed."""

from msr.protocol.errors import ProtocolError

TIME_UNITS = frozenset({"tick"})
QUANTITY_UNITS = frozenset({"unit.item", "unit.claim", "unit.resource"})


def require_time_unit(unit: str) -> str:
    if unit not in TIME_UNITS:
        raise ProtocolError(f"invalid time unit: {unit}")
    return unit


def require_quantity_unit(unit: str) -> str:
    if unit not in QUANTITY_UNITS:
        raise ProtocolError(f"invalid quantity unit: {unit}")
    return unit
