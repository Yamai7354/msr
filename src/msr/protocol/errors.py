"""Protocol validation errors."""

from msr.contracts.errors import ContractError


class ProtocolError(ContractError):
    """Raised when a time, identity, unit, digest, or switch rule fails."""
