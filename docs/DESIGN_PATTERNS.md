# Design Patterns Documentation — University Resource Booking System (URBS)

> **Course:** Software Design & Architecture Lab — Bahria University, Islamabad Campus (Fall 2026)  
> **Instructor:** Aima Zahoor  
> **Group Members:** Ameer Hamza Athar (`01-134232-040`), Aryan Akram (`01-134232-113`), Muhammad Ahmed (`01-134232-196`)  
> **Patterns Documented:** 5 GoF Patterns (1 Creational, 1 Structural, 3 Behavioral)

---

## 1. Factory Method *(Creational)*

- **Name & Category:** Factory Method — **Creational** design pattern.
- **Problem It Solves:** The system supports three distinct bookable university resource types (`Classroom`, `Laboratory`, `Projector`), each requiring type-specific validation (e.g., seat capacity vs. workstation count vs. unit count) and instantiation into its concrete subclass. Scattering `if resource_type == ...` creation blocks across `main.py` demo seeding and `ResourceRepository` row reconstruction duplicates validation rules and tightly couples callers to concrete resource classes.
- **Why It Suits This Project:** `ResourceFactoryRegistry` and the `ResourceCreator` subclasses provide a single, extensible creation point for all resources. Adding a fourth resource type later (such as `Auditorium`) only requires adding one new `Resource` subclass and one new `ResourceCreator` subclass without rewriting repository or seeding logic.
- **Where & How It Is Implemented:**
  - `backend/app/domain/resource.py` — `Resource` base class and concrete subclasses `Classroom`, `Laboratory`, `Projector`.
  - `backend/app/domain/resource_factory.py` — abstract `ResourceCreator` (`create_resource`), concrete creators (`ClassroomCreator`, `LaboratoryCreator`, `ProjectorCreator`), and `ResourceFactoryRegistry.get_creator(resource_type)`.
  - `backend/app/infrastructure/resource_repository.py` — `_row_to_resource()` reconstructs SQLite rows through `ResourceFactoryRegistry`.
  - `backend/app/main.py` — `create_app(db_path)` seeds the 3 demo resources through `ResourceFactoryRegistry`.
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

---

## 3. Observer *(Behavioral)*

- **Name & Category:** Observer — **Behavioral** design pattern.
- **Problem It Solves:** When an Admin approves, rejects, or cancels a student's reservation, the booking owner needs an in-app notification—without coupling `domain/` entities to SQLite or hardcoding notification SQL inside `BookingFacade`. At the same time, when a booking owner cancels their *own* reservation, they should not receive a redundant self-notification.
- **Why It Suits This Project:** Splitting the pattern cleanly across layers keeps `BookingEvent`, `BookingObserver`, and `BookingEventSubject` pure stdlib in `domain/observer.py`, while `DatabaseNotificationObserver` lives in `application/notification_observer.py` so it can depend on `NotificationRepository` (`infrastructure/`). Future notification channels (email, audit log) can attach new observers without modifying `BookingFacade`.
- **Recipient Policy:**
  - **Admin approves, rejects, or cancels a booking:** notifies the **booking owner** (`booking.user_id`).
  - **Owner cancels own booking (`actor_user_id == target_user_id`):** emits **0 notifications**.
- **Where & How It Is Implemented:**
  - `backend/app/domain/observer.py` — `BookingEvent`, `BookingObserver` ABC, and `BookingEventSubject` (`attach`, `detach`, `notify`).
  - `backend/app/application/notification_observer.py` — `DatabaseNotificationObserver` persisting alerts through `NotificationRepository`.
- **Implementation Code (`backend/app/domain/observer.py` & `backend/app/application/notification_observer.py`):**

```python
class BookingObserver(ABC):
    """Subscriber interface implemented by concrete notification handlers."""

    @abstractmethod
    def update(self, event: BookingEvent) -> None:
        """Handle a booking lifecycle event."""


class BookingEventSubject:
    """Publisher that broadcasts BookingEvent updates to attached observers."""

    def __init__(self) -> None:
        self._observers: list[BookingObserver] = []

    def attach(self, observer: BookingObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def detach(self, observer: BookingObserver) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event: BookingEvent) -> None:
        for observer in list(self._observers):
            observer.update(event)


class DatabaseNotificationObserver(BookingObserver):
    """Saves in-app notifications for booking owners on Admin actions."""

    def __init__(self, notification_repo: NotificationRepository) -> None:
        self._repo = notification_repo

    def update(self, event: BookingEvent) -> None:
        if (
            event.status == BookingStatus.CANCELLED
            and event.actor_user_id is not None
            and event.actor_user_id == event.target_user_id
        ):
            return
        self._repo.create(event.target_user_id, event.booking_id, event.message)
```

---

## 4. Facade *(Structural)*

- **Name & Category:** Facade — **Structural** design pattern.
- **Problem It Solves:** Executing a university booking workflow (such as approving or cancelling a reservation) coordinates multiple subsystems: `UserRepository` (role verification), `ResourceRepository`, `BookingRepository` (loading, overlap queries, saving), `Booking` / `BookingState` (validation and lifecycle transitions), and `BookingEventSubject` (broadcasting notifications). Exposing all of these directly to FastAPI route handlers would tightly couple the presentation layer to internal domain and database details.
- **Why It Suits This Project:** `BookingFacade` acts as the sole application orchestrator (no separate `BookingService`) providing one clean, plain-English method per user action (`create_booking`, `approve_booking`, `reject_booking`, `cancel_booking`, etc.). **Facade vs. Domain Rules:** business rules (campus hours `08:00–18:00`, overlap math, and legal state transitions) live inside `Booking` and `BookingState`; `BookingFacade` only coordinates fetching, invoking those rules, saving, and notifying.
- **Where & How It Is Implemented:**
  - `backend/app/application/booking_facade.py` — `BookingFacade`.
- **Implementation Code (`backend/app/application/booking_facade.py`):**

```python
class BookingFacade:
    """Single entry point for web routes to execute university booking workflows."""

    def __init__(
        self,
        user_repo: UserRepository,
        resource_repo: ResourceRepository,
        booking_repo: BookingRepository,
        notification_repo: NotificationRepository,
        subject: BookingEventSubject,
    ) -> None:
        self._users = user_repo
        self._resources = resource_repo
        self._bookings = booking_repo
        self._notifications = notification_repo
        self._subject = subject

    def approve_booking(self, booking_id: int, admin_user_id: int) -> Booking:
        admin = self._require_admin(admin_user_id)
        booking = self._get_booking_or_raise(booking_id)

        if booking.status == BookingStatus.PENDING:
            conflicts = self._bookings.find_approved_conflicts(
                booking.resource_id,
                booking.booking_date,
                booking.start_time,
                booking.end_time,
                exclude_booking_id=booking.id,
            )
            if conflicts:
                raise BookingConflictError(
                    "Cannot approve: another approved booking already occupies this time slot."
                )

        booking.approve()
        self._bookings.update_status(booking.id, booking.status, None)
        self._subject.notify(
            BookingEvent(
                booking_id=booking.id,
                target_user_id=booking.user_id,
                status=booking.status,
                message=f"Booking #{booking.id} was approved by {admin.name}.",
                actor_user_id=admin.id,
            )
        )
        return booking
```

---

## 5. Strategy *(Behavioral)*

- **Name & Category:** Strategy — **Behavioral** design pattern.
- **Problem It Solves:** Different university departments or exam periods may prioritize pending booking requests differently—for example, ranking **Faculty** requests ahead of **Student** requests during normal weeks, or strictly **First-Come-First-Served (FCFS)** during open study weeks. Hardcoding sorting rules inside `BookingFacade` makes switching policies brittle.
- **Why It Suits This Project:** `PriorityStrategy` encapsulates queue ordering behind a single `sort_pending(bookings, users_by_id)` method injected into `BookingFacade`, allowing `FacultyFirstPriorityStrategy` and `FirstComeFirstServedStrategy` to be swapped cleanly without editing `BookingFacade`.
- **Where & How It Is Implemented:**
  - `backend/app/domain/priority_strategy.py` — `PriorityStrategy` ABC, `FacultyFirstPriorityStrategy`, and `FirstComeFirstServedStrategy`.
  - `backend/app/application/booking_facade.py` — `BookingFacade.list_pending_bookings()` delegates ordering to `self._priority_strategy.sort_pending(...)`.
- **Implementation Code (`backend/app/domain/priority_strategy.py`):**

```python
class PriorityStrategy(ABC):
    @abstractmethod
    def sort_pending(self, bookings: list[Booking], users_by_id: dict[int, User]) -> list[Booking]:
        """Return bookings ordered according to this strategy."""

class FacultyFirstPriorityStrategy(PriorityStrategy):
    def sort_pending(self, bookings: list[Booking], users_by_id: dict[int, User]) -> list[Booking]:
        def sort_key(booking: Booking) -> tuple[int, int]:
            user = users_by_id.get(booking.user_id)
            rank = 0 if user and user.role in (UserRole.FACULTY, UserRole.ADMIN) else 1
            return (rank, booking.id or 0)
        return sorted(bookings, key=sort_key)
```
