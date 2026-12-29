"""Canonical world snapshot records."""

from msr.contracts.base import ContentHash, Identifier, NonNegativeInt, StrictModel
from msr.contracts.entity import EntityRecord
from msr.contracts.environment import RelationSeed, ResourceSeed


class WorldSnapshot(StrictModel):
    world_id: Identifier
    branch_id: Identifier
    revision: NonNegativeInt
    constitution_digest: ContentHash
    specification_hash: ContentHash
    logical_time: NonNegativeInt
    entities: tuple[EntityRecord, ...]
    resources: tuple[ResourceSeed, ...]
    relations: tuple[RelationSeed, ...]
