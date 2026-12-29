"""Consumer draft decisions. Prose and genre text are not executable laws."""

from typing import Annotated, Literal

from pydantic import Field

from msr.contracts.base import Identifier, NonEmptyStr, NonNegativeInt, SchemaVersion, StrictModel

DecisionStatus = Literal[
    "explicit",
    "inherited",
    "delegated",
    "excluded",
    "unresolved",
    "discoverable",
]
DecisionKind = Literal["mandatory_mechanic", "optional_descriptive", "genre", "rule"]
Confidence = Annotated[int, Field(ge=0, le=100)]


class DraftDecision(StrictModel):
    schema_version: SchemaVersion
    key: Identifier
    status: DecisionStatus
    kind: DecisionKind
    value: str | int | bool | None = None
    origin: NonEmptyStr
    confidence: Confidence
    edited_revision: NonNegativeInt
