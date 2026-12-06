"""Factory Method pattern (Creational) for instantiating concrete Resource subclasses.

Each ResourceCreator validates type-specific rules and constructs its concrete
Resource subclass so main.py seeding and ResourceRepository never scatter if/elif
instantiation blocks.
"""

from abc import ABC, abstractmethod

from app.domain.enums import ResourceType
from app.domain.exceptions import ValidationError
from app.domain.resource import Classroom, Laboratory, Projector, Resource


class ResourceCreator(ABC):
    """Abstract Creator declaring the Factory Method `create_resource`."""

    @abstractmethod
    def create_resource(
        self,
        id: int | None,
        name: str,
        location: str,
        capacity: int,
        metadata: str,
    ) -> Resource:
        """Validate inputs and return a concrete Resource subclass."""

    @staticmethod
    def _validate_common(name: str, capacity: int, capacity_label: str) -> str:
        cleaned_name = name.strip()
        if not cleaned_name:
            raise ValidationError("Resource name cannot be blank.")
        if capacity <= 0:
            raise ValidationError(f"{capacity_label} must be greater than 0.")
        return cleaned_name


class ClassroomCreator(ResourceCreator):
    """Concrete Creator that produces validated Classroom objects."""

    def create_resource(
        self,
        id: int | None,
        name: str,
        location: str,
        capacity: int,
        metadata: str,
    ) -> Classroom:
        cleaned_name = self._validate_common(name, capacity, "Classroom seat capacity")
        return Classroom(
            id=id,
            name=cleaned_name,
            resource_type=ResourceType.CLASSROOM,
            location=location.strip(),
            capacity=capacity,
            metadata=metadata.strip(),
        )


class LaboratoryCreator(ResourceCreator):
    """Concrete Creator that produces validated Laboratory objects."""

    def create_resource(
        self,
        id: int | None,
        name: str,
        location: str,
        capacity: int,
        metadata: str,
    ) -> Laboratory:
        cleaned_name = self._validate_common(name, capacity, "Laboratory workstation count")
        return Laboratory(
            id=id,
            name=cleaned_name,
            resource_type=ResourceType.LABORATORY,
            location=location.strip(),
            capacity=capacity,
            metadata=metadata.strip(),
        )


class ProjectorCreator(ResourceCreator):
    """Concrete Creator that produces validated Projector objects."""

    def create_resource(
        self,
        id: int | None,
        name: str,
        location: str,
        capacity: int,
        metadata: str,
    ) -> Projector:
        cleaned_name = self._validate_common(name, capacity, "Projector unit count")
        return Projector(
            id=id,
            name=cleaned_name,
            resource_type=ResourceType.PROJECTOR,
            location=location.strip(),
            capacity=capacity,
            metadata=metadata.strip(),
        )


class ResourceFactoryRegistry:
    """Lookup map returning the concrete ResourceCreator for a given ResourceType."""

    _CREATORS: dict[ResourceType, ResourceCreator] = {
        ResourceType.CLASSROOM: ClassroomCreator(),
        ResourceType.LABORATORY: LaboratoryCreator(),
        ResourceType.PROJECTOR: ProjectorCreator(),
    }

    @classmethod
    def get_creator(cls, resource_type: ResourceType) -> ResourceCreator:
        creator = cls._CREATORS.get(resource_type)
        if creator is None:
            raise ValidationError(f"Unsupported resource type: {resource_type}")
        return creator
