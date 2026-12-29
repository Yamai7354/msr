"""Deterministic identity protocol. Wall-clock time is never an input."""

from msr.contracts.base import ID_PATTERN
from msr.protocol.canonical import digest
from msr.protocol.errors import ProtocolError


def deterministic_id(
    *,
    kind: str,
    world_id: str,
    branch_id: str,
    causal_id: str,
    sequence: int,
    handler_id: str,
    handler_version: str,
) -> str:
    if sequence < 0:
        raise ProtocolError("identity sequence must be nonnegative")
    token = digest(
        {
            "kind": kind,
            "world_id": world_id,
            "branch_id": branch_id,
            "causal_id": causal_id,
            "sequence": sequence,
            "handler_id": handler_id,
            "handler_version": handler_version,
        }
    )
    value = f"{kind}.{token[:32]}"
    if not ID_PATTERN.fullmatch(value):
        raise ProtocolError(f"deterministic id is malformed: {value}")
    return value


def require_unique_ids(ids: list[str] | tuple[str, ...], label: str) -> None:
    seen: set[str] = set()
    for item in ids:
        if item in seen:
            raise ProtocolError(f"duplicate {label}: {item}")
        seen.add(item)
