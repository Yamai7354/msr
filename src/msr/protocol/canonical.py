"""Canonical serialization and stable digests."""

import hashlib
import json
from typing import Any

from pydantic import BaseModel

from msr.protocol.errors import ProtocolError


def _reject_non_canonical(value: Any) -> Any:
    if isinstance(value, float):
        raise ProtocolError("canonical serialization rejects float values")
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise ProtocolError("canonical serialization requires string keys")
        return {key: _reject_non_canonical(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_reject_non_canonical(item) for item in value]
    if value is None or isinstance(value, str | int | bool):
        return value
    raise ProtocolError(f"canonical serialization rejects {type(value).__name__}")


def canonical_data(value: BaseModel | dict[str, Any] | list[Any]) -> Any:
    if isinstance(value, BaseModel):
        payload = value.model_dump(mode="json")
    else:
        payload = value
    return _reject_non_canonical(payload)


def canonical_bytes(value: BaseModel | dict[str, Any] | list[Any]) -> bytes:
    encoded = json.dumps(
        canonical_data(value),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    )
    return encoded.encode("utf-8")


def digest(value: BaseModel | dict[str, Any] | list[Any]) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()
