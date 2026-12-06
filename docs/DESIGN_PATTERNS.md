# Design Patterns Documentation — University Resource Booking System (Solo MVP)

> **Course:** Software Design & Architecture Lab — Bahria University Islamabad (Fall 2026)  
> **Patterns Documented:** 4 GoF Patterns (1 Creational, 1 Structural, 2 Behavioral)

---

## 1. Factory Method *(Creational)*

- **Name & Category:** Factory Method — **Creational** design pattern.
- **Problem It Solves:** The system supports three distinct bookable university resource types (`Classroom`, `Laboratory`, `Projector`), each requiring type-specific validation (e.g., seat capacity vs. workstation count vs. unit count) and instantiation into its concrete subclass. Scattering `if resource_type == ...` creation blocks across `main.py` demo seeding and `ResourceRepository` row reconstruction duplicates validation rules and tightly couples callers to concrete resource classes.
- **Why It Suits This Project:** `ResourceFactoryRegistry` and the `ResourceCreator` subclasses provide a single, extensible creation point for all resources. Adding a fourth resource type later (such as `Auditorium`) only requires adding one new `Resource` subclass and one new `ResourceCreator` subclass without rewriting repository or seeding logic.
- **Where & How It Is Implemented:**
  - `backend/app/domain/resource.py` — `Resource` base class and concrete subclasses `Classroom`, `Laboratory`, `Projector`.
  - `backend/app/domain/resource_factory.py` — abstract `ResourceCreator` (`create_resource`), concrete creators (`ClassroomCreator`, `LaboratoryCreator`, `ProjectorCreator`), and `ResourceFactoryRegistry.get_creator(resource_type)`.
  - `backend/app/infrastructure/resource_repository.py` — `_row_to_resource()` reconstructs SQLite rows through `ResourceFactoryRegistry`.
  - `backend/app/main.py` *(wired in Task 4.5)* — `create_app(db_path)` seeds the 3 demo resources through `ResourceFactoryRegistry`.
- **Implementation Code (`backend/app/domain/resource_factory.py`):**

```python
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
```
