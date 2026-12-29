"""Canonical store errors."""

from msr.contracts.errors import ContractError


class StoreError(ContractError):
    """Raised when bootstrap or a store read fails closed."""
