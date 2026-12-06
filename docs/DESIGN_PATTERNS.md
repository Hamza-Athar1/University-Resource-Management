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

---

## 2. State *(Behavioral)*

- **Name & Category:** State — **Behavioral** design pattern.
- **Problem It Solves:** A university booking moves through strict lifecycle rules (`Pending → Approved / Rejected / Cancelled`; `Approved → Cancelled`), while `Rejected` and `Cancelled` are terminal states. Scattering `if booking.status == ...` conditionals across service methods is error-prone, and storing both a mutable `status` field and a separate `state` object risks them drifting out of sync.
- **Why It Suits This Project:** `Booking.state` (`BookingState`) is the **single source of truth**, and `Booking.status` is a read-only `@property` returning `self.state.status`. Each state class permits only valid transitions and raises `InvalidStateTransitionError` (mapped to **HTTP `409 Conflict`**) on illegal calls, while `BookingRepository` restores hydrated bookings via `state_from_status(...)`.
- **Where & How It Is Implemented:**
  - `backend/app/domain/booking_state.py` — `BookingState` base class, concrete states (`PendingState`, `ApprovedState`, `RejectedState`, `CancelledState`), and `state_from_status()`.
  - `backend/app/domain/booking.py` — `Booking.state` field, `@property status`, and delegating `approve()`, `reject()`, `cancel()` methods.
  - `backend/app/infrastructure/booking_repository.py` — `_row_to_booking()` rebuilds `state` using `state_from_status(BookingStatus(row["status"]))`.
- **Implementation Code (`backend/app/domain/booking_state.py`):**

```python
class BookingState(ABC):
    """Base state: rejects every transition unless a subclass explicitly allows it."""

    status: BookingStatus

    def approve(self, booking: Booking) -> None:
        raise InvalidStateTransitionError(f"Cannot approve a {self.status.value} booking.")

    def reject(self, booking: Booking, reason: str | None) -> None:
        raise InvalidStateTransitionError(f"Cannot reject a {self.status.value} booking.")

    def cancel(self, booking: Booking) -> None:
        raise InvalidStateTransitionError(f"Cannot cancel a {self.status.value} booking.")


class PendingState(BookingState):
    """Initial state: can transition to Approved, Rejected, or Cancelled."""

    status = BookingStatus.PENDING

    def approve(self, booking: Booking) -> None:
        booking.state = ApprovedState()

    def reject(self, booking: Booking, reason: str | None) -> None:
        booking.rejection_reason = reason.strip() if reason else None
        booking.state = RejectedState()

    def cancel(self, booking: Booking) -> None:
        booking.state = CancelledState()


class ApprovedState(BookingState):
    """Approved reservation: may still be Cancelled, cannot be approved or rejected again."""

    status = BookingStatus.APPROVED

    def cancel(self, booking: Booking) -> None:
        booking.state = CancelledState()
```
