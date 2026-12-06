"""Unit tests for the Factory Method pattern and repository hydration (Task 4.1)."""

import pytest

from app.domain.enums import ResourceType
from app.domain.exceptions import ValidationError
from app.domain.resource import Classroom, Laboratory, Projector
from app.domain.resource_factory import (
    ClassroomCreator,
    LaboratoryCreator,
    ProjectorCreator,
    ResourceFactoryRegistry,
)
from app.infrastructure.database import DatabaseConnection
from app.infrastructure.resource_repository import ResourceRepository


def test_registry_returns_concrete_creators_and_subclasses() -> None:
    classroom_creator = ResourceFactoryRegistry.get_creator(ResourceType.CLASSROOM)
    lab_creator = ResourceFactoryRegistry.get_creator(ResourceType.LABORATORY)
    projector_creator = ResourceFactoryRegistry.get_creator(ResourceType.PROJECTOR)

    assert isinstance(classroom_creator, ClassroomCreator)
    assert isinstance(lab_creator, LaboratoryCreator)
    assert isinstance(projector_creator, ProjectorCreator)

    room = classroom_creator.create_resource(None, "Room 101", "Block B", 40, "Whiteboard")
    lab = lab_creator.create_resource(None, "CS Lab 1", "Block A", 30, "30 PCs")
    proj = projector_creator.create_resource(None, "Epson 1", "AV Desk", 1, "4000 lumens")

    assert isinstance(room, Classroom)
    assert room.resource_type == ResourceType.CLASSROOM
    assert isinstance(lab, Laboratory)
    assert lab.resource_type == ResourceType.LABORATORY
    assert isinstance(proj, Projector)
    assert proj.resource_type == ResourceType.PROJECTOR


@pytest.mark.parametrize(
    "resource_type",
    [ResourceType.CLASSROOM, ResourceType.LABORATORY, ResourceType.PROJECTOR],
)
def test_creators_reject_non_positive_capacity_and_blank_name(
    resource_type: ResourceType,
) -> None:
    creator = ResourceFactoryRegistry.get_creator(resource_type)

    with pytest.raises(ValidationError):
        creator.create_resource(None, "Valid Name", "Block A", 0, "Info")

    with pytest.raises(ValidationError):
        creator.create_resource(None, "   ", "Block A", 5, "Info")


def test_resource_repository_hydrates_concrete_subclasses_via_factory() -> None:
    db = DatabaseConnection(":memory:")
    db.init_schema()
    repo = ResourceRepository(db)

    lab = ResourceFactoryRegistry.get_creator(ResourceType.LABORATORY).create_resource(
        None, "Physics Lab", "Block C", 25, "Oscilloscopes"
    )
    saved = repo.create(lab)
    loaded = repo.get_by_id(saved.id)

    assert isinstance(loaded, Laboratory)
    assert loaded.name == "Physics Lab"
    db.close()
