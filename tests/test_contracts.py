"""MSR-002 contract validation and JSON round-trip checks."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from msr.contracts import (
    ActionReceipt,
    ActionRequest,
    ContractError,
    DraftDecision,
    EntityRecord,
    EnvironmentSpec,
    HostGrant,
    LawDefinition,
    ObservationEnvelope,
    WorldEvent,
    parse_action_request,
    parse_contract,
    parse_host_grant,
)
from msr.contracts.base import Rate, ScopedRef

EXAMPLES = Path("examples/contracts")


def load_example(name: str) -> dict:
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    ("filename", "model"),
    [
        ("environment.json", EnvironmentSpec),
        ("law.json", LawDefinition),
        ("entity.json", EntityRecord),
        ("action_request.json", ActionRequest),
        ("host_grant.json", HostGrant),
        ("receipt.json", ActionReceipt),
        ("event.json", WorldEvent),
        ("observation.json", ObservationEnvelope),
        ("draft_decision.json", DraftDecision),
    ],
)
def test_example_round_trip_exact(filename: str, model: type) -> None:
    payload = load_example(filename)
    parsed = parse_contract(model, payload)
    dumped = parsed.model_dump(mode="json")
    restored = parse_contract(model, dumped)
    assert restored == parsed
    assert restored.model_dump(mode="json") == dumped


def test_unknown_fields_are_denied() -> None:
    payload = load_example("action_request.json")
    payload["unexpected"] = True
    with pytest.raises(ContractError):
        parse_action_request(payload)


def test_missing_ids_are_denied() -> None:
    payload = load_example("action_request.json")
    payload["request_id"] = ""
    with pytest.raises(ContractError):
        parse_action_request(payload)

    payload = load_example("environment.json")
    del payload["environment_id"]
    with pytest.raises(ContractError):
        parse_contract(EnvironmentSpec, payload)


def test_invalid_rates_are_denied() -> None:
    with pytest.raises(ValidationError):
        Rate.model_validate({"numerator": 0, "denominator": 1})
    with pytest.raises(ValidationError):
        Rate.model_validate({"numerator": 1, "denominator": -1})
    with pytest.raises(ValidationError):
        Rate.model_validate({"numerator": 1.5, "denominator": 1})

    payload = load_example("environment.json")
    payload["real_time_rate"] = {"numerator": 0, "denominator": 1}
    with pytest.raises(ContractError):
        parse_contract(EnvironmentSpec, payload)


def test_malformed_pointers_are_denied() -> None:
    with pytest.raises(ValidationError):
        ScopedRef.model_validate(
            {
                "world_id": "world.agent-test",
                "local_id": "place.depot",
                "pointer": "components/0",
            }
        )
    with pytest.raises(ValidationError):
        ScopedRef.model_validate(
            {
                "world_id": "world.agent-test",
                "local_id": "place.depot",
                "pointer": "/bad~escape",
            }
        )

    payload = load_example("entity.json")
    payload["containment"]["pointer"] = "not-a-pointer"
    with pytest.raises(ContractError):
        parse_contract(EntityRecord, payload)


def test_self_forged_host_grant_is_denied() -> None:
    payload = load_example("action_request.json")
    payload["host_grant"] = load_example("host_grant.json")
    with pytest.raises(ContractError, match="self-forged"):
        parse_action_request(payload)

    payload = load_example("action_request.json")
    payload["role"] = "author"
    payload["principal_id"] = "attacker"
    with pytest.raises(ContractError, match="self-forged"):
        parse_action_request(payload)


def test_host_grant_is_parsed_only_as_a_separate_object() -> None:
    grant = parse_host_grant(load_example("host_grant.json"))
    request = parse_action_request(load_example("action_request.json"))
    assert grant.bound_actor_id == request.actor_id
    assert "host_grant" not in request.model_dump()


def test_unresolved_required_fields_cannot_compile() -> None:
    payload = load_example("environment.json")
    payload["unresolved_required"] = ["logical_time_unit"]
    with pytest.raises(ContractError):
        parse_contract(EnvironmentSpec, payload)
