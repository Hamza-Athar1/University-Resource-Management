"""Resource base class and concrete subclasses (Classroom, Laboratory, Projector)."""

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


@dataclass
class Classroom(Resource):
    """Lecture or seminar classroom (capacity = seat count)."""


@dataclass
class Laboratory(Resource):
    """University computer or science laboratory (capacity = workstation count)."""


@dataclass
class Projector(Resource):
    """Portable AV projector unit (capacity = unit count, typically 1)."""
