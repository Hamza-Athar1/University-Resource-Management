# Software Architecture Document — University Resource Booking System (URBS)

> **Course:** Software Design & Architecture Lab — Bahria University, Islamabad Campus (Fall 2026)  
> **Instructor:** Aima Zahoor  
> **Group Members:** Ameer Hamza Athar (`01-134232-040`), Aryan Akram (`01-134232-113`), Muhammad Ahmed (`01-134232-196`)  
> **Submission Deadline:** 12 Dec 2026

---

## 1. Chosen Architectural Style & Plain-Language Analogy

**Chosen Style:** **Layered Architecture** — strict top-down call flow `presentation/ → application/ → infrastructure/`, with `domain/` acting as a **shared pure-Python model layer** that all three layers may import while `domain/` imports **nothing** from any of them. The web UI is server-rendered directly by `presentation/` using FastAPI + Jinja2 HTML templates.

**Plain-Language Analogy:**  
Think of a university administrative office with three vertically stacked departments that all read from the same printed **University Rulebook** (`domain/`). The **Reception Desk** (`presentation/`) hands students and admins paper forms (Jinja2 HTML), checks their basic inputs, and hands back updated pages—it never walks into the archive cabinet itself. Behind the desk, the **Office Coordinator** (`application/`) runs each workflow through one counter (`BookingFacade`) and triggers notices (`DatabaseNotificationObserver`) by calling the **Filing Clerks** (`infrastructure/`), who read and write folders in the **SQLite Archive** (`urms.db`). Because every floor reads the shared Rulebook (`domain/`) and only calls the floor below it, changing how pages look or how data is stored never breaks core university rules.

---

## 2. Justification, Advantages, and Limitations

### Why Layered Architecture Fits This Project
1. **Direct Code-to-Folder Proof:** The three execution layers (`presentation/`, `application/`, `infrastructure/`) plus the shared pure-Python model (`domain/`) map 1-to-1 to packages on disk, making compliance easy to prove with `grep` and defend in a viva.
2. **Single-Language Simplicity for Solo Delivery:** FastAPI + Jinja2 keeps the entire application in Python + plain HTML, eliminating Node/Vite build overhead, CORS config, and duplicate TypeScript DTOs within a 6-day solo schedule.
3. **Pure, Fast-Tested Domain Layer:** Because `domain/` imports only the Python standard library, all patterns (**Factory Method**, **State**, **Observer** abstractions) and booking rules run in millisecond unit tests without FastAPI or SQLite.
4. **Natural Home for Structural Facade & Observer Wiring:** `application/` houses `BookingFacade` (our sole orchestrator—no redundant `BookingService`) and `DatabaseNotificationObserver`, bridging domain events to `NotificationRepository` without polluting `domain/`.

### Advantages
- **Clear separation of concerns:** HTML rendering/HTTP status mapping, use-case orchestration, domain rules, and SQL queries stay isolated.
- **High unit-testability:** Core booking logic and state transitions test cleanly in isolation.
- **Easy solo viva walkthrough:** Every request follows one predictable path (`Browser → Router → BookingFacade → Repository → SQLite`).

### Honest Limitations
- **Pass-through boilerplate:** Simple reads (such as listing resources) still route through `Router → BookingFacade → Repository`.
- **Discipline required:** Bypassing `BookingFacade` to put SQL in `presentation/` or rules in `infrastructure/` breaks the architecture—guarded by our automated `grep` checks in Phase 6.
- **Single-process SQLite ceiling:** Ideal for a local university demo (`check_same_thread=False`); production campus traffic would later swap `infrastructure/` repositories to PostgreSQL.

---

## 3. Architecture Diagram (PlantUML)

Saved also at [architecture.puml](file:///c:/CODING/Project/docs/uml/architecture.puml).

```plantuml
@startuml architecture
title University Resource Booking System - Layered Architecture (Solo MVP)

skinparam componentStyle rectangle
skinparam shadowing false
skinparam linetype ortho

package "Client Tier (Browser)" {
  [HTML Pages + Local CSS\n(Jinja2 Rendered Forms\n& /static/style.css)] as Browser
}

package "Backend (Python / FastAPI - Layered Architecture)" {

  [Composition Root\nmain.py (create_app)] as Main

  package "1. Presentation Layer\n(backend/app/presentation/)" as Presentation {
    [FastAPI Routers\nauth_routes, resource_routes,\nbooking_routes, notification_routes] as Routers
    [Jinja2 Templates\n(presentation/templates/)] as Templates
  }

  package "2. Application Layer\n(backend/app/application/)" as Application {
    [BookingFacade\n(Facade Pattern)\nbooking_facade.py] as Facade
    [DatabaseNotificationObserver\n(Observer Concrete Subscriber)\nnotification_observer.py] as NotifObs
  }

  package "3. Infrastructure Layer\n(backend/app/infrastructure/)" as Infrastructure {
    [SQLite Repositories\nUserRepository, ResourceRepository,\nBookingRepository, NotificationRepository] as Repos
    [DatabaseConnection\n(sqlite3 check_same_thread=False\n+ Schema + User Seed)\ndatabase.py] as DBConn
  }

  package "Shared Domain Model\n(backend/app/domain/ — stdlib only)" as Domain {
    [Entities & Rules\nUser, Resource, Booking,\nEnums, DomainExceptions] as Entities
    [ResourceCreator\n(Factory Method Pattern)\nresource_factory.py] as Factory
    [BookingState\n(State Pattern)\nPending / Approved /\nRejected / Cancelled] as State
    [BookingEventSubject & BookingObserver\n(Observer Abstractions)\nobserver.py] as Observer
  }

  note bottom of Domain
    Shared model package (not a 4th bottom layer):
    imported by all three layers;
    imports none of them.
  end note
}

database "SQLite Database\n(urms.db)" as SQLite

Browser --> Routers : HTTP Form POST / GET\n(Cookie / X-User-Id)
Routers ..> Templates : renders HTML views
Routers --> Facade : calls use-case methods

Main ..> Routers : mounts & injects Facade
Main ..> Facade : constructs
Main ..> NotifObs : attaches to Subject
Main ..> Repos : constructs
Main ..> Factory : seeds demo resources via\nResourceFactoryRegistry

Facade --> Repos : loads & saves aggregates
Facade --> Entities : delegates rules
Facade --> State : triggers transitions
Facade --> Observer : publishes BookingEvent

NotifObs ..|> Observer : implements BookingObserver
NotifObs --> Repos : persists Notification via\nNotificationRepository

Routers ..> Entities : maps DomainError & Enums
Repos --> Entities : maps SQL rows <-> Domain objects
Repos --> Factory : reconstructs Resource subclasses
Repos --> DBConn : executes parameterized SQL
DBConn --> SQLite : reads / writes

@enduml
```

---

## 4. Components / Layers & Strict Dependency Rules

Call flow is strictly top-down: **`presentation/ → application/ → infrastructure/`**.  
`domain/` is the **shared model layer** imported by all three layers, and imports **nothing** from any of them.

| Component / Layer | Location | Responsibilities | May Import / Depend On | May **NOT** Import / Depend On |
|---|---|---|---|---|
| **1. Presentation** | `backend/app/presentation/` | FastAPI routes, Jinja2 HTML templates, parsing form/query inputs, reading simulated user cookie/`X-User-Id`, mapping `DomainError` to HTTP status (`400`, `403`, `404`, `409`) | `application/`, `domain/`, `fastapi`, `jinja2` | `infrastructure/`, `sqlite3`, raw SQL |
| **2. Application** | `backend/app/application/` | `BookingFacade` (sole orchestrator: role checks, conflict checks, state transitions, event publishing) and `DatabaseNotificationObserver` | `domain/`, `infrastructure/` | `presentation/`, FastAPI (`Request`, `HTTPException`), `jinja2` |
| **3. Infrastructure** | `backend/app/infrastructure/` | SQLite connection (`check_same_thread=False`), schema creation, demo seeding, parameterized `?` SQL CRUD repositories | `domain/`, Python `sqlite3` | `presentation/`, `application/`, FastAPI |
| **Shared Domain Model** | `backend/app/domain/` | Pure entities (`User`, `Resource`, `Booking`, `Notification`), **Factory Method**, **State**, **Observer** abstractions, time-slot & overlap rules | Python stdlib only (`abc`, `dataclasses`, `datetime`, `enum`) | `presentation/`, `application/`, `infrastructure/`, FastAPI, Jinja2, `sqlite3` |

*(Note: `backend/app/main.py` exposes `create_app(db_path: str = "urms.db")` as the thin **composition root**: it initializes `DatabaseConnection`, builds the 4 repositories, seeds demo users and seeds demo resources via `ResourceFactoryRegistry`, attaches `DatabaseNotificationObserver` to `BookingEventSubject`, instantiates `BookingFacade`, and mounts FastAPI routers.)*

---

## 5. Communication Rules Between Components

1. **Browser ↔ Presentation (`HTTP Form POST / GET` + HTML):**
   - Plain HTML `<form method="post">` and `<a href="...">` requests hit FastAPI routes in `presentation/` (with HTMX as an optional Day 5 enhancement only if time permits).
   - **Out-of-Scope Authentication (*ASSUMPTION*):** Real authentication (passwords, hashing, sessions, JWT) is out of scope. Selecting a demo user on `/login` stores a `user_id` cookie for browser forms, and `dependencies.py` accepts either that cookie or the `X-User-Id` HTTP header (for automated `TestClient` tests).
2. **Presentation → Application (`Python Method Calls + HTTP Error Mapping`):**
   - Routes call a single `BookingFacade` method and either redirect/re-render HTML or return JSON/status codes in API tests.
   - `DomainError` exceptions map deterministically:
     - `ValidationError` → **`400 Bad Request`**
     - `UnauthorizedActionError` → **`403 Forbidden`**
     - `NotFoundError` → **`404 Not Found`**
     - `BookingConflictError` → **`409 Conflict`**
     - `InvalidStateTransitionError` → **`409 Conflict`**
3. **Booking Conflict & Approval Rules:**
   - **`create_booking`** immediately checks `BookingRepository.find_approved_conflicts(...)` and raises `BookingConflictError` (**HTTP `409`**) if the slot overlaps an **already `APPROVED`** booking on that resource. Multiple `PENDING` requests on an otherwise free slot are allowed.
   - **`approve_booking`** **rechecks** `find_approved_conflicts(...)` immediately before transitioning `PENDING → APPROVED`, blocking double-bookings if a competing request was approved first (**HTTP `409`**).
   - **Back-to-back touching slots** (e.g., `09:00–10:00` and `10:00–11:00`) are **allowed** (`existing.start < new.end and new.start < existing.end` is false when endpoints touch).
4. **Role & Authorization Rules:**
   - **Cancel:** Only the **booking owner** (`booking.user_id == actor.id`) or an **`Admin`** may cancel a booking; anyone else (e.g., `student2` trying to cancel `student1`'s booking) raises `UnauthorizedActionError` (**HTTP `403 Forbidden`**).
   - **Approve / Reject:** Only an **`Admin`** may approve or reject a booking; a **`Student`** attempting either raises `UnauthorizedActionError` (**HTTP `403 Forbidden`**).
5. **Application ↔ Domain & Infrastructure:**
   - `BookingFacade` delegates domain validation/state transitions to `Booking`/`BookingState`, persists via repositories, and fires `BookingEventSubject.notify(event)`.
   - `DatabaseNotificationObserver` (`application/notification_observer.py`) receives `BookingEvent` and saves a notification row via `NotificationRepository` (`infrastructure/`).
   - **Notification Recipient Policy:**
     - **Approve (`PENDING → APPROVED`):** notify the **booking owner** (`booking.user_id`).
     - **Reject (`PENDING → REJECTED`):** notify the **booking owner** (`booking.user_id`).
     - **Cancel by Admin (`actor.id != booking.user_id`):** notify the **booking owner** (`booking.user_id`).
     - **Cancel by Owner (`actor.id == booking.user_id`):** **no notification** is emitted (avoids redundant self-notifications for an action the user just performed).

---

## 6. Exact Project Folder Structure

```text
Project/
├── docs/
│   ├── ARCHITECTURE.md                 # Architectural single source of truth (this file)
│   ├── IMPLEMENTATION_PLAN.md          # Sequential solo build plan with time estimates
│   ├── REQUIREMENTS.md                 # Task 1: overview, roles, FRs, NFRs, scope
│   ├── DESIGN_PATTERNS.md              # Task 4: pattern write-ups + real code excerpts
│   ├── DEMO_SCRIPT.md                  # 5-minute live demo + test walkthrough
│   ├── REPORT.md                       # Final compiled report + References page (last)
│   ├── REPORT.pdf / REPORT.docx        # Exported final report with embedded UML images
│   └── uml/
│       ├── architecture.puml           # Task 3: Layered architecture diagram
│       ├── use_case.puml               # Task 2 (1/3 required): Use Case diagram
│       ├── class_diagram.puml          # Task 2 (2/3 required): Class diagram (1:1 with code)
│       ├── sequence_diagram.puml       # Task 2 (3/3 required): Sequence diagram
│       ├── activity_diagram.puml       # [Optional if instructor confirms 5 required]
│       └── state_machine.puml          # [Optional if instructor confirms 5 required]
└── backend/
    ├── requirements.txt                # fastapi, uvicorn, jinja2, python-multipart, pytest, httpx
    ├── urms.db                         # Auto-created SQLite database file (gitignored)
    ├── app/
    │   ├── __init__.py
    │   ├── main.py                     # Composition root: create_app(db_path), DI wiring, factory seeding
    │   ├── presentation/               # [Layer 1: Presentation]
    │   │   ├── __init__.py
    │   │   ├── dependencies.py         # Cookie / X-User-Id simulated role helper
    │   │   ├── auth_routes.py          # GET/POST /login (demo Student / Admin switcher)
    │   │   ├── resource_routes.py      # GET / (browse & filter 3 resource types)
    │   │   ├── booking_routes.py       # POST /bookings, GET /bookings, /cancel, /admin, /approve, /reject
    │   │   ├── notification_routes.py  # GET /notifications (plain chronological list)
    │   │   ├── static/                 # Offline dashboard stylesheet (style.css mounted at /static)
    │   │   └── templates/              # Jinja2 HTML views
    │   │       ├── base.html           # Shared layout, /static/style.css link, nav & demo user bar
    │   │       ├── resources.html      # Browse/filter resources + Booking Request form
    │   │       ├── my_bookings.html    # Student bookings list + Cancel form
    │   │       ├── admin_queue.html    # Admin Pending queue + Approve / Reject forms + 409 alert
    │   │       └── notifications.html  # Simple chronological notifications list
    │   ├── application/                # [Layer 2: Application]
    │   │   ├── __init__.py
    │   │   ├── booking_facade.py       # Facade Pattern: BookingFacade (sole orchestrator)
    │   │   └── notification_observer.py # Observer Concrete Subscriber: DatabaseNotificationObserver
    │   ├── infrastructure/             # [Layer 3: Infrastructure]
    │   │   ├── __init__.py
    │   │   ├── database.py             # sqlite3(check_same_thread=False), schema init, demo user seed
    │   │   ├── user_repository.py      # User queries
    │   │   ├── resource_repository.py  # Resource queries (reconstructs via ResourceFactoryRegistry)
    │   │   ├── booking_repository.py   # Booking CRUD + SQL overlap query (rebuilds via state_from_status)
    │   │   └── notification_repository.py # Notification create & list_by_user
    │   └── domain/                     # [Shared Domain Model Layer — stdlib only]
    │       ├── __init__.py
    │       ├── enums.py                # UserRole, ResourceType, BookingStatus
    │       ├── exceptions.py           # DomainError hierarchy
    │       ├── user.py                 # User dataclass
    │       ├── resource.py             # Resource base + Classroom, Laboratory, Projector
    │       ├── resource_factory.py     # Factory Method Pattern: ResourceCreator subclasses
    │       ├── booking_state.py        # State Pattern: Pending/Approved/Rejected/Cancelled
    │       ├── booking.py              # Booking entity (`state` source of truth, `status` property) + slot/overlap logic
    │       └── observer.py             # Observer Abstractions: Notification, BookingEvent, BookingObserver, BookingEventSubject
    └── tests/
        ├── test_resource_factory.py    # Unit tests: Factory Method
        ├── test_booking_state.py       # Unit tests: State transitions & dynamic-date time checks
        ├── test_observer.py            # Unit tests: Observer notification rules (admin vs owner cancel)
        ├── test_booking_facade.py      # Unit tests: Facade, conflicts, back-to-back slots, roles (`tmp_path`/`:memory:`)
        └── test_api_integration.py     # FastAPI TestClient via create_app(str(tmp_path / "test.db")); never touches urms.db
```

---

## 7. Design Pattern Map (4 GoF Patterns: 1 Creational, 1 Structural, 2 Behavioral)

### Pattern 1: Factory Method *(Creational)*
- **Problem:** The system manages three resource types (`Classroom`, `Laboratory`, `Projector`), each with type-specific validation and metadata (e.g., seat capacity vs. workstation count vs. lumens/portability). Scattering `if/elif` creation blocks across `main.py` demo seeding and `ResourceRepository` row reconstruction duplicates creation rules and couples callers to concrete subclasses.
- **Why It Fits:** Centralizes polymorphic `Resource` creation in dedicated creator classes (`ResourceFactoryRegistry`) while callers depend only on `Resource`.
- **Location:** `backend/app/domain/resource_factory.py` (`ResourceCreator`, `ClassroomCreator`, `LaboratoryCreator`, `ProjectorCreator`, `ResourceFactoryRegistry`) and `backend/app/domain/resource.py` (invoked from `main.py` composition root when seeding and from `ResourceRepository` when hydrating rows).
- **Code Sketch:**
```python
class ResourceCreator(ABC):
    @abstractmethod
    def create_resource(self, id: int | None, name: str, location: str,
                        capacity: int, metadata: str) -> Resource:
        pass

class LaboratoryCreator(ResourceCreator):
    def create_resource(self, id, name, location, capacity, metadata) -> Resource:
        if capacity <= 0:
            raise ValidationError("Laboratory must have >= 1 workstation.")
        return Laboratory(id=id, name=name, location=location,
                          capacity=capacity, metadata=metadata)
```

### Pattern 2: Facade *(Structural)*
- **Problem:** Booking actions coordinate role verification, SQLite repositories, conflict checks, `BookingState` transitions, and `BookingEventSubject` notifications. Putting that orchestration inside FastAPI routes couples HTML handlers to domain and database details.
- **Why It Fits:** `BookingFacade` (our sole application orchestrator—no separate `BookingService`) exposes one simple method per user action to `presentation/`. *(Viva note — Facade vs. rules: domain rules such as campus hours, overlap checks, and state transitions live inside `Booking` and `BookingState`; `BookingFacade` only coordinates fetching, invoking those domain rules, saving, and notifying.)*
- **Location:** `backend/app/application/booking_facade.py` (`BookingFacade`).
- **Code Sketch:**
```python
class BookingFacade:
    def __init__(self, user_repo, resource_repo, booking_repo, notification_repo, subject):
        self._users = user_repo
        self._resources = resource_repo
        self._bookings = booking_repo
        self._notifications = notification_repo
        self._subject = subject

    def approve_booking(self, booking_id: int, admin_user_id: int) -> Booking:
        admin = self._require_role(admin_user_id, UserRole.ADMIN)
        booking = self._get_booking_or_raise(booking_id)
        if self._bookings.find_approved_conflicts(
            booking.resource_id, booking.booking_date, booking.start_time, booking.end_time, booking.id
        ):
            raise BookingConflictError("Resource already has an approved booking in this time slot.")
        booking.approve()
        self._bookings.update_status(booking.id, booking.status, None)
        self._subject.notify(BookingEvent(booking.id, booking.user_id, BookingStatus.APPROVED,
                                          f"Booking #{booking.id} approved by {admin.name}."))
        return booking
```

### Pattern 3: State *(Behavioral)*
- **Problem:** A booking moves through a strict lifecycle (`Pending → Approved / Rejected / Cancelled`; `Approved → Cancelled`), while `Rejected` and `Cancelled` are terminal. Checking status strings with `if/elif` across methods is brittle, and storing both a mutable `status` field and a separate `state` object risks them drifting out of sync.
- **Why It Fits:** `Booking.state` (`BookingState`) is the **single source of truth** on `Booking`, and `Booking.status` is a read-only `@property` returning `self.state.status`. Each concrete state permits only legal transitions and raises `InvalidStateTransitionError` (**HTTP `409 Conflict`**) on illegal calls, while `BookingRepository` rebuilds hydrated bookings via `state_from_status(BookingStatus(row["status"]))`.
- **Location:** `backend/app/domain/booking_state.py` (`BookingState`, `PendingState`, `ApprovedState`, `RejectedState`, `CancelledState`, `state_from_status`) used by `Booking` in `backend/app/domain/booking.py`.
- **Code Sketch:**
```python
class BookingState(ABC):
    status: BookingStatus
    def approve(self, booking: "Booking") -> None:
        raise InvalidStateTransitionError(f"Cannot approve a {self.status.value} booking.")
    def reject(self, booking: "Booking", reason: str | None) -> None:
        raise InvalidStateTransitionError(f"Cannot reject a {self.status.value} booking.")
    def cancel(self, booking: "Booking") -> None:
        raise InvalidStateTransitionError(f"Cannot cancel a {self.status.value} booking.")

class PendingState(BookingState):
    status = BookingStatus.PENDING
    def approve(self, booking: "Booking") -> None:
        booking.state = ApprovedState()
    def reject(self, booking: "Booking", reason: str | None) -> None:
        booking.rejection_reason = reason
        booking.state = RejectedState()
    def cancel(self, booking: "Booking") -> None:
        booking.state = CancelledState()
```

### Pattern 4: Observer *(Behavioral)*
- **Problem:** Requesters need notifications when an Admin acts on their booking (approve, reject, or admin-initiated cancel) without coupling `domain/` entities to SQLite or notifying users redundantly when they cancel their own booking.
- **Why It Fits:** `BookingEventSubject` and `BookingObserver` live purely in `domain/observer.py`, while `DatabaseNotificationObserver` lives in `application/notification_observer.py` so it can depend on `NotificationRepository` (`infrastructure/`) cleanly. Events notify the **booking owner** on Admin approve/reject/cancel, and emit **no notification** on owner self-cancel.
- **Location:** `backend/app/domain/observer.py` and `backend/app/application/notification_observer.py`.
- **Code Sketch:**
```python
# backend/app/domain/observer.py
class BookingObserver(ABC):
    @abstractmethod
    def update(self, event: BookingEvent) -> None:
        pass

class BookingEventSubject:
    def __init__(self) -> None:
        self._observers: list[BookingObserver] = []

    def attach(self, observer: BookingObserver) -> None:
        self._observers.append(observer)

    def notify(self, event: BookingEvent) -> None:
        for observer in self._observers:
            observer.update(event)

# backend/app/application/notification_observer.py
class DatabaseNotificationObserver(BookingObserver):
    def __init__(self, notification_repo: NotificationRepository) -> None:
        self._repo = notification_repo

    def update(self, event: BookingEvent) -> None:
        self._repo.create(event.target_user_id, event.booking_id, event.message)
```

---

## 8. Domain Model Summary (Baseline for `class_diagram.puml` & SQLite)

### Core Entities & Attributes (Phase 3 Plain Data Classes → Phase 4 Behavior)
1. **`User`** (`users` table)
   - Fields: `id: int | None`, `name: str`, `email: str`, `role: UserRole` (`STUDENT | ADMIN`)
2. **`Resource`** (`resources` table)
   - Fields: `id: int | None`, `name: str`, `resource_type: ResourceType` (`CLASSROOM | LABORATORY | PROJECTOR`), `location: str`, `capacity: int`, `metadata: str`
   - Phase 4 Subclasses: `Classroom`, `Laboratory`, `Projector` (created via `ResourceFactoryRegistry`)
3. **`Booking`** (`bookings` table)
   - Fields: `id: int | None`, `user_id: int`, `resource_id: int`, `booking_date: date`, `start_time: time`, `end_time: time`, `purpose: str`, `state: BookingState` (single source of truth, defaulting to `PendingState()`), `rejection_reason: str | None`, `created_at: datetime`
   - Derived Property & Behavior (Phase 4): `@property def status(self) -> BookingStatus` returns `self.state.status`; `validate_time_slot()`, `overlaps_with(start, end)`, `approve()`, `reject(reason)`, `cancel()`. `BookingRepository` rebuilds hydrated objects using `state_from_status(BookingStatus(row["status"]))`.
4. **`Notification`** (`notifications` table)
   - Fields: `id: int | None`, `user_id: int`, `booking_id: int`, `message: str`, `created_at: datetime`

### Relationships
- `User` **1 ──< 0..*** `Booking`
- `Resource` **1 ──< 0..*** `Booking`
- `User` **1 ──< 0..*** `Notification`
- `Booking` **1 ── 1** `BookingState`
- `main.py` (`create_app`) & `ResourceRepository` **──>** `ResourceFactoryRegistry` (sole `Resource` creation path)
- `BookingFacade` **──>** `UserRepository`, `ResourceRepository`, `BookingRepository`, `NotificationRepository`, `BookingEventSubject`
- `BookingEventSubject` **1 ──> 0..*** `BookingObserver` (`DatabaseNotificationObserver` **──>** `NotificationRepository`)

### Seeded Demo Accounts *(ASSUMPTION — Auth Out of Scope)*
- `student1@bahria.edu.pk` (`Sara Khan`, `STUDENT`)
- `student2@bahria.edu.pk` (`Ali Raza`, `STUDENT`)
- `admin1@bahria.edu.pk` (`Lab-in-Charge Bilal`, `ADMIN`)

---

## 9. Coding Conventions & Viva-Readiness Rules

1. **Simple Over Clever:** No metaclasses, no ORMs, no complex JS frameworks. You must be able to explain every line in the viva.
2. **Explain Every Piece After Writing It:** After each task/component is written during implementation, summarize what it does and why before moving on.
3. **Facade vs. Domain Rules (Viva Note):** Domain rules (campus hours `08:00–18:00`, overlap math, and legal state transitions) live inside `Booking` and `BookingState`; `BookingFacade` only coordinates repository calls, domain methods, and observer notifications.
4. **Isolated Test Databases:** `main.py` exposes `create_app(db_path: str = "urms.db")`; all `TestClient` and integration tests pass `str(tmp_path / "test.db")` (and unit tests use `:memory:` or `tmp_path`) so tests never touch `urms.db`.
5. **Dynamic Test Dates:** All unit and integration tests MUST compute dates via `date.today() + timedelta(days=...)` (never hardcoded calendar strings).
6. **SQLite Thread Safety:** Open SQLite with `sqlite3.connect(db_path, check_same_thread=False)` in `database.py` and use parameterized `?` SQL queries everywhere.
7. **Zero Layer Violations:** Verified via Phase 6 `grep` checks (`presentation` never imports `infrastructure` or `sqlite3`; `application` never imports `presentation` or `fastapi`; `infrastructure` never imports `application` or `presentation`; `domain` imports stdlib only).

---

## 10. Traceability Matrix (Requirements → UML → Code → Tests)

| Req ID | Functional Requirement | Use Case | Primary Classes / Files | Pattern / Layer | Verification Test |
|---|---|---|---|---|---|
| **FR-1** | Simulated role switching via seeded demo accounts (`student1`, `student2`, `admin1` via cookie / `X-User-Id`; real auth out of scope) | UC-1: Select Demo Role | `User`, `UserRepository`, `auth_routes.py`, `base.html` | Presentation + Infrastructure + Shared Domain | `test_api_integration.py::test_login_switch_role` |
| **FR-2** | Browse & filter university resources across 3 types (`Classroom`, `Laboratory`, `Projector`) seeded via Factory | UC-2: Browse Resources | `Resource`, `Classroom/Laboratory/Projector`, `ResourceFactoryRegistry`, `main.py`, `resources.html` | **Factory Method** (Domain) + Presentation | `test_resource_factory.py` & `test_api_integration.py::test_list_and_filter_resources` |
| **FR-3** | Submit booking request (`08:00–18:00`, no past date) & reject immediately if slot overlaps an `APPROVED` booking (`409`) | UC-3: Request Booking | `Booking.validate_time_slot`, `BookingFacade.create_booking`, `resources.html` | Shared Domain + **Facade** (App) | `test_booking_facade.py::test_create_booking_validation_and_approved_conflict` |
| **FR-4** | Recheck overlaps on `approve_booking` and return HTTP `409` on conflict | UC-5: Review Pending Queue | `BookingRepository.find_approved_conflicts`, `BookingFacade.approve_booking`, `admin_queue.html` | **Facade** (App) + Infrastructure | `test_booking_facade.py::test_rejects_overlapping_approval` |
| **FR-5** | Enforce lifecycle transitions (`Pending → Approved/Rejected/Cancelled`, `Approved → Cancelled`) with HTTP `409` on invalid transitions | UC-4: Cancel Booking, UC-5 | `BookingState` (`PendingState`, `ApprovedState`, `RejectedState`, `CancelledState`), `my_bookings.html` | **State** (Domain) | `test_booking_state.py` |
| **FR-6** | Notify booking owner on Admin approve, reject, or cancel (and emit no notification on owner self-cancel) | UC-6: View Notifications | `BookingEventSubject`, `DatabaseNotificationObserver`, `notifications.html` | **Observer** (Domain + App) | `test_observer.py` |
| **FR-7** | Enforce role & ownership permissions (only Admin approves/rejects; only booking owner or Admin cancels; others get HTTP `403`) | UC-4, UC-5 | `BookingFacade.approve_booking`, `BookingFacade.reject_booking`, `BookingFacade.cancel_booking`, `booking_routes.py` | **Facade** (App) + Presentation | `test_booking_facade.py::test_student_cannot_cancel_another_students_booking` & `test_api_integration.py::test_student_cancel_other_student_booking_returns_403` |

---

## 11. External Libraries & Tools (For Report References Page)

| Tool / Library | Purpose | License / Source |
|---|---|---|
| **Python 3.13 & `sqlite3`** | Backend runtime and embedded relational database (`check_same_thread=False`) | Python Software Foundation License — https://docs.python.org/3/ |
| **FastAPI** | Python web framework for routes, form handling, and error mapping | MIT License — https://fastapi.tiangolo.com/ |
| **Uvicorn** | ASGI server running FastAPI locally | BSD-3-Clause — https://www.uvicorn.org/ |
| **Jinja2 & `python-multipart`** | Server-side HTML template rendering and HTML form parsing | BSD-3-Clause — https://jinja.palletsprojects.com/ |
| **Custom Local CSS (`static/style.css`)** | Offline responsive university dashboard styling (zero external CDN dependency) | Project-authored (`backend/app/presentation/static/style.css`) |
| **pytest & httpx** | Automated backend unit and integration testing (`TestClient`) | MIT / BSD-3-Clause — https://docs.pytest.org/ |
| **PlantUML** | Text-to-UML diagram generation | GPL / Eclipse Public License — https://plantuml.com/ |
