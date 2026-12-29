"""Non-disableable engine invariants."""

from msr.protocol.errors import ProtocolError

CORE_INVARIANTS = frozenset(
    {
        "identity",
        "authority",
        "causality",
        "commit_gate",
        "receipt_integrity",
        "isolation",
    }
)


def require_core_invariants(disabled: list[str] | tuple[str, ...] | set[str]) -> None:
    blocked = sorted(CORE_INVARIANTS.intersection(disabled))
    if blocked:
        raise ProtocolError(
            "non-disableable invariants cannot be switched off: " + ", ".join(blocked)
        )

    if disabled:
        raise ProtocolError("unknown disabled invariants: " + ", ".join(sorted(disabled)))
