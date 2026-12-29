"""Host grant contract. Hosts issue grants; action payloads may not."""

from typing import Literal

from pydantic import model_validator

from msr.contracts.base import Identifier, SchemaVersion, StrictModel

HostRole = Literal["actor", "author"]


class HostGrant(StrictModel):
    schema_version: SchemaVersion
    principal_id: Identifier
    world_id: Identifier
    branch_id: Identifier
    role: HostRole
    bound_actor_id: Identifier | None = None
    action_scope: tuple[Identifier, ...]
    target_scope: tuple[Identifier, ...]

    @model_validator(mode="after")
    def actor_role_requires_bound_actor(self) -> "HostGrant":
        if self.role == "actor" and self.bound_actor_id is None:
            raise ValueError("actor grant requires bound_actor_id")
        if self.role == "author" and self.bound_actor_id is not None:
            raise ValueError("author grant cannot bind an actor")
        if not self.action_scope:
            raise ValueError("action_scope is required")
        return self
