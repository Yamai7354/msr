"""Shared strict types for MSR contracts."""

import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

ID_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9._:-]{0,127}$")
HASH_PATTERN = re.compile(r"^[a-f0-9]{64}$")
POINTER_PATTERN = re.compile(r"^(?:/(?:[^~/]|~0|~1)*)*$")

SchemaVersion = Literal["1.0.0"]
Identifier = Annotated[str, Field(min_length=1, max_length=128, pattern=ID_PATTERN.pattern)]
ContentHash = Annotated[str, Field(pattern=HASH_PATTERN.pattern)]
JsonPointer = Annotated[str, Field(pattern=POINTER_PATTERN.pattern)]
NonEmptyStr = Annotated[str, Field(min_length=1)]
NonNegativeInt = Annotated[int, Field(ge=0)]
PositiveInt = Annotated[int, Field(gt=0)]


class StrictModel(BaseModel):
    """Fail-closed contract base: no extra fields, no silent coercion."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        strict=True,
        str_strip_whitespace=True,
    )


class PackRef(StrictModel):
    pack_id: Identifier
    version: NonEmptyStr


class Rate(StrictModel):
    """Positive rational rate. Zero, negative, and non-integer parts are invalid."""

    numerator: PositiveInt
    denominator: PositiveInt


class Quantity(StrictModel):
    amount: int
    unit: Identifier


class Provenance(StrictModel):
    author_id: Identifier
    source: NonEmptyStr
    recorded_at_logical: NonNegativeInt | None = None


class VisibilityPolicy(StrictModel):
    default: Literal["public", "private", "scoped"]
    hidden_fields: tuple[JsonPointer, ...] = ()


class TemplateRef(StrictModel):
    template_id: Identifier
    version: NonEmptyStr
    content_hash: ContentHash


class ScopedRef(StrictModel):
    world_id: Identifier
    local_id: Identifier
    pointer: JsonPointer | None = None
