"""Action receipt contract."""

from typing import Literal

from msr.contracts.base import (
    ContentHash,
    Identifier,
    NonNegativeInt,
    SchemaVersion,
    StrictModel,
)

ReceiptStatus = Literal[
    "committed",
    "rejected",
    "stale",
    "unsupported",
    "deferred",
    "indeterminate",
]


class ActionReceipt(StrictModel):
    schema_version: SchemaVersion
    request_id: Identifier
    request_hash: ContentHash
    world_id: Identifier
    branch_id: Identifier
    caller_id: Identifier
    status: ReceiptStatus
    pre_revision: NonNegativeInt
    post_revision: NonNegativeInt
    laws_applied: tuple[Identifier, ...]
    event_ids: tuple[Identifier, ...]
    public_reason: str
    private_reason: str
    trace_ref: Identifier
