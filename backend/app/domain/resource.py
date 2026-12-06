"""Resource base data model (concrete subclasses added in Task 4.1)."""

from dataclasses import dataclass

from app.domain.enums import ResourceType


@dataclass
class Resource:
    """Shared fields for every bookable university resource."""

    id: int | None
    name: str
    resource_type: ResourceType
    location: str
    capacity: int
    metadata: str
