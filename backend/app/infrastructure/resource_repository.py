"""SQLite repository for university resources (Infrastructure layer)."""

import sqlite3

from app.domain.enums import ResourceType
from app.domain.resource import Resource
from app.domain.resource_factory import ResourceFactoryRegistry
from app.infrastructure.database import DatabaseConnection


class ResourceRepository:
    """Persists and queries Resource rows, hydrating subclasses via ResourceFactoryRegistry."""

    def __init__(self, db: DatabaseConnection) -> None:
        self._db = db

    def create(self, resource: Resource) -> Resource:
        conn = self._db.connect()
        cursor = conn.execute(
            """
            INSERT INTO resources (name, resource_type, location, capacity, metadata)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                resource.name,
                resource.resource_type.value,
                resource.location,
                resource.capacity,
                resource.metadata,
            ),
        )
        conn.commit()
        resource.id = cursor.lastrowid
        return resource

    def update(self, resource: Resource) -> Resource:
        conn = self._db.connect()
        conn.execute(
            """
            UPDATE resources
            SET name = ?, location = ?, capacity = ?, metadata = ?
            WHERE id = ?
            """,
            (
                resource.name,
                resource.location,
                resource.capacity,
                resource.metadata,
                resource.id,
            ),
        )
        conn.commit()
        return resource

    def get_by_id(self, resource_id: int) -> Resource | None:
        row = (
            self._db.connect()
            .execute(
                "SELECT id, name, resource_type, location, capacity, metadata FROM resources WHERE id = ?",
                (resource_id,),
            )
            .fetchone()
        )
        return self._row_to_resource(row) if row else None

    def list_all(self, resource_type: ResourceType | None = None) -> list[Resource]:
        conn = self._db.connect()
        if resource_type is None:
            rows = conn.execute(
                "SELECT id, name, resource_type, location, capacity, metadata FROM resources ORDER BY id"
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, name, resource_type, location, capacity, metadata
                FROM resources
                WHERE resource_type = ?
                ORDER BY id
                """,
                (resource_type.value,),
            ).fetchall()
        return [self._row_to_resource(row) for row in rows]

    @staticmethod
    def _row_to_resource(row: sqlite3.Row) -> Resource:
        resource_type = ResourceType(row["resource_type"])
        creator = ResourceFactoryRegistry.get_creator(resource_type)
        return creator.create_resource(
            id=row["id"],
            name=row["name"],
            location=row["location"],
            capacity=row["capacity"],
            metadata=row["metadata"],
        )
