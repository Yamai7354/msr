"""Payload parsers that keep host grants off untrusted action requests."""

import json
from collections.abc import Mapping
from typing import Any

from pydantic import ValidationError

from msr.contracts.action import ActionRequest
from msr.contracts.base import StrictModel
from msr.contracts.errors import ContractError
from msr.contracts.grant import HostGrant

FORGED_GRANT_KEYS = frozenset(
    {
        "host_grant",
        "grant",
        "hostGrant",
        "principal_id",
        "role",
        "bound_actor_id",
        "action_scope",
        "target_scope",
    }
)


def _as_mapping(payload: Mapping[str, Any] | object) -> Mapping[str, Any]:
    if not isinstance(payload, Mapping):
        raise ContractError("payload must be an object")
    return payload


def parse_action_request(payload: Mapping[str, Any] | object) -> ActionRequest:
    data = _as_mapping(payload)
    forged = sorted(FORGED_GRANT_KEYS.intersection(data))
    if forged:
        raise ContractError(
            "host grant must be supplied separately; rejected self-forged fields: "
            + ", ".join(forged)
        )
    return parse_contract(ActionRequest, data)


def parse_host_grant(payload: Mapping[str, Any] | object) -> HostGrant:
    return parse_contract(HostGrant, payload)


def parse_contract[T: StrictModel](model: type[T], payload: Mapping[str, Any] | object) -> T:
    data = _as_mapping(payload)
    try:
        return model.model_validate_json(json.dumps(data))
    except (TypeError, ValueError, ValidationError) as exc:
        raise ContractError(str(exc)) from exc
