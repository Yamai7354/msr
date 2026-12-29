"""SQLite reference store. Bootstrap is atomic and worlds stay isolated."""

import json
import sqlite3
from pathlib import Path

from msr.compiler.compile import constitution_hash, specification_hash
from msr.compiler.coverage import build_review
from msr.compiler.models import BootstrapPlan, CompiledEnvironment
from msr.contracts.entity import EntityRecord
from msr.contracts.environment import EnvironmentSpec, RelationSeed, ResourceSeed
from msr.contracts.parse import parse_contract
from msr.packs.registry import PackRegistry
from msr.store.errors import StoreError
from msr.store.models import WorldSnapshot
from msr.store.validate import validate_bootstrap

SCHEMA = """
CREATE TABLE IF NOT EXISTS worlds (
    world_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    revision INTEGER NOT NULL,
    constitution_digest TEXT NOT NULL,
    specification_hash TEXT NOT NULL,
    logical_time INTEGER NOT NULL,
    compiled_json TEXT NOT NULL,
    PRIMARY KEY (world_id, branch_id)
);
CREATE TABLE IF NOT EXISTS constitutions (
    world_id TEXT NOT NULL,
    constitution_digest TEXT NOT NULL,
    compiled_json TEXT NOT NULL,
    PRIMARY KEY (world_id, constitution_digest)
);
CREATE TABLE IF NOT EXISTS specifications (
    world_id TEXT NOT NULL,
    specification_hash TEXT NOT NULL,
    spec_json TEXT NOT NULL,
    PRIMARY KEY (world_id, specification_hash)
);
CREATE TABLE IF NOT EXISTS bootstrap_reviews (
    world_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    plan_json TEXT NOT NULL,
    PRIMARY KEY (world_id, branch_id),
    FOREIGN KEY (world_id, branch_id) REFERENCES worlds (world_id, branch_id)
);
CREATE TABLE IF NOT EXISTS entities (
    world_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    record_json TEXT NOT NULL,
    lifecycle TEXT NOT NULL,
    PRIMARY KEY (world_id, branch_id, entity_id)
);
CREATE TABLE IF NOT EXISTS components (
    world_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    schema_id TEXT NOT NULL,
    schema_version TEXT NOT NULL,
    values_json TEXT NOT NULL,
    PRIMARY KEY (world_id, branch_id, entity_id, schema_id)
);
CREATE TABLE IF NOT EXISTS resources (
    world_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    resource_id TEXT NOT NULL,
    record_json TEXT NOT NULL,
    PRIMARY KEY (world_id, branch_id, resource_id)
);
CREATE TABLE IF NOT EXISTS relations (
    world_id TEXT NOT NULL,
    branch_id TEXT NOT NULL,
    relation_id TEXT NOT NULL,
    record_json TEXT NOT NULL,
    PRIMARY KEY (world_id, branch_id, relation_id)
);
"""


class SqliteStore:
    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._connection = sqlite3.connect(self._path)
        self._connection.isolation_level = None
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.executescript(SCHEMA)

    def bootstrap(
        self,
        spec: EnvironmentSpec,
        compiled: CompiledEnvironment,
        plan: BootstrapPlan,
        *,
        registry: PackRegistry,
    ) -> WorldSnapshot:
        branch_id = validate_bootstrap(spec, compiled, plan, registry)
        compiled_json = json.dumps(compiled.model_dump(mode="json"), sort_keys=True)
        try:
            self._connection.execute("BEGIN IMMEDIATE")
            existing = self._connection.execute(
                "SELECT 1 FROM worlds WHERE world_id = ? AND branch_id = ?",
                (spec.environment_id, branch_id),
            ).fetchone()
            if existing is not None:
                raise StoreError(f"world already bootstrapped: {spec.environment_id}")
            self._connection.execute(
                """
                INSERT INTO constitutions (world_id, constitution_digest, compiled_json)
                VALUES (?, ?, ?)
                """,
                (spec.environment_id, compiled.constitution_digest, compiled_json),
            )
            self._connection.execute(
                """
                INSERT INTO worlds (
                    world_id, branch_id, revision, constitution_digest,
                    specification_hash, logical_time, compiled_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    spec.environment_id,
                    branch_id,
                    0,
                    compiled.constitution_digest,
                    compiled.specification_hash,
                    0,
                    compiled_json,
                ),
            )
            self._connection.execute(
                "INSERT INTO specifications (world_id, specification_hash, spec_json) "
                "VALUES (?, ?, ?)",
                (spec.environment_id, compiled.specification_hash, spec.model_dump_json()),
            )
            self._connection.execute(
                "INSERT INTO bootstrap_reviews (world_id, branch_id, plan_json) VALUES (?, ?, ?)",
                (spec.environment_id, branch_id, plan.model_dump_json()),
            )
            for entity in spec.initial_entities:
                self._insert_entity(entity)
            for resource in spec.initial_resources:
                self._connection.execute(
                    """
                    INSERT INTO resources (world_id, branch_id, resource_id, record_json)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        spec.environment_id,
                        branch_id,
                        resource.resource_id,
                        json.dumps(resource.model_dump(mode="json"), sort_keys=True),
                    ),
                )
            for relation in spec.initial_relations:
                self._connection.execute(
                    """
                    INSERT INTO relations (world_id, branch_id, relation_id, record_json)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        spec.environment_id,
                        branch_id,
                        relation.relation_id,
                        json.dumps(relation.model_dump(mode="json"), sort_keys=True),
                    ),
                )
            self._connection.execute("COMMIT")
        except Exception:
            if self._connection.in_transaction:
                self._connection.execute("ROLLBACK")
            raise
        return self.get_world(spec.environment_id, branch_id)

    def get_world(self, world_id: str, branch_id: str) -> WorldSnapshot:
        row = self._connection.execute(
            """
            SELECT revision, constitution_digest, specification_hash, logical_time
            FROM worlds WHERE world_id = ? AND branch_id = ?
            """,
            (world_id, branch_id),
        ).fetchone()
        if row is None:
            raise StoreError(f"unknown world: {world_id}/{branch_id}")
        compiled = self.get_constitution(world_id, row[1])
        self.get_specification(world_id, row[2])
        plan = self.get_bootstrap_plan(world_id, branch_id)
        if compiled.specification_hash != row[2] or plan.constitution_digest != row[1]:
            raise StoreError("world version integrity mismatch")
        entities = tuple(
            parse_contract(EntityRecord, json.loads(item[0]))
            for item in self._connection.execute(
                """
                SELECT record_json FROM entities
                WHERE world_id = ? AND branch_id = ?
                ORDER BY entity_id
                """,
                (world_id, branch_id),
            )
        )
        resources = tuple(
            parse_contract(ResourceSeed, json.loads(item[0]))
            for item in self._connection.execute(
                """
                SELECT record_json FROM resources
                WHERE world_id = ? AND branch_id = ?
                ORDER BY resource_id
                """,
                (world_id, branch_id),
            )
        )
        relations = tuple(
            parse_contract(RelationSeed, json.loads(item[0]))
            for item in self._connection.execute(
                """
                SELECT record_json FROM relations
                WHERE world_id = ? AND branch_id = ?
                ORDER BY relation_id
                """,
                (world_id, branch_id),
            )
        )
        return WorldSnapshot(
            world_id=world_id,
            branch_id=branch_id,
            revision=row[0],
            constitution_digest=row[1],
            specification_hash=row[2],
            logical_time=row[3],
            entities=entities,
            resources=resources,
            relations=relations,
        )

    def get_specification(self, world_id: str, spec_hash: str) -> EnvironmentSpec:
        row = self._connection.execute(
            "SELECT spec_json FROM specifications WHERE world_id = ? AND specification_hash = ?",
            (world_id, spec_hash),
        ).fetchone()
        if row is None:
            raise StoreError("unknown specification version")
        spec = parse_contract(EnvironmentSpec, json.loads(row[0]))
        if spec.environment_id != world_id or specification_hash(spec) != spec_hash:
            raise StoreError("stored specification integrity mismatch")
        return spec

    def get_constitution(self, world_id: str, compiled_hash: str) -> CompiledEnvironment:
        row = self._connection.execute(
            "SELECT compiled_json FROM constitutions "
            "WHERE world_id = ? AND constitution_digest = ?",
            (world_id, compiled_hash),
        ).fetchone()
        if row is None:
            raise StoreError("unknown constitution version")
        compiled = parse_contract(CompiledEnvironment, json.loads(row[0]))
        if (
            compiled.environment_id != world_id
            or compiled.constitution_digest != compiled_hash
            or constitution_hash(compiled) != compiled_hash
        ):
            raise StoreError("stored constitution integrity mismatch")
        return compiled

    def get_bootstrap_plan(self, world_id: str, branch_id: str) -> BootstrapPlan:
        row = self._connection.execute(
            "SELECT plan_json FROM bootstrap_reviews WHERE world_id = ? AND branch_id = ?",
            (world_id, branch_id),
        ).fetchone()
        if row is None:
            raise StoreError("unknown bootstrap review")
        plan = parse_contract(BootstrapPlan, json.loads(row[0]))
        compiled = self.get_constitution(world_id, plan.constitution_digest)
        if (
            plan.environment_id != world_id
            or compiled.switch_config.branch_id != branch_id
            or plan.specification_hash != compiled.specification_hash
            or plan.selected_packs != compiled.selected_packs
            or plan.confirmed_hash != plan.constitution_digest
            or plan.review_hash != build_review(compiled, plan.decisions).review_hash
            or plan.confirmed_review_hash != plan.review_hash
        ):
            raise StoreError("stored bootstrap review integrity mismatch")
        return plan

    def get_entity(self, world_id: str, branch_id: str, entity_id: str) -> EntityRecord:
        row = self._connection.execute(
            """
            SELECT record_json FROM entities
            WHERE world_id = ? AND branch_id = ? AND entity_id = ?
            """,
            (world_id, branch_id, entity_id),
        ).fetchone()
        if row is None:
            raise StoreError(f"unknown entity: {entity_id}")
        return parse_contract(EntityRecord, json.loads(row[0]))

    def close(self) -> None:
        self._connection.close()

    def _insert_entity(self, entity: EntityRecord) -> None:
        self._connection.execute(
            """
            INSERT INTO entities (world_id, branch_id, entity_id, record_json, lifecycle)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                entity.world_id,
                entity.branch_id,
                entity.entity_id,
                json.dumps(entity.model_dump(mode="json"), sort_keys=True),
                entity.lifecycle,
            ),
        )
        for component in entity.components:
            self._connection.execute(
                """
                INSERT INTO components (
                    world_id, branch_id, entity_id, schema_id, schema_version, values_json
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    entity.world_id,
                    entity.branch_id,
                    entity.entity_id,
                    component.schema_id,
                    component.schema_version,
                    json.dumps(component.values, sort_keys=True),
                ),
            )
