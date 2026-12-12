# University Resource Booking System (URBS) — Project Report

**Course:** Software Design & Architecture Lab (Fall 2026)  
**Instructor:** Aima Zahoor  
**Institution:** Bahria University, Islamabad Campus (Department of Computer Science)  
**Submission Date:** 12 Dec 2026  

### Group Members

| Name | Enrollment / Roll No. |
|---|---|
| **Ameer Hamza Athar** | `01-134232-040` |
| **Aryan Akram** | `01-134232-113` |
| **Muhammad Ahmed** | `01-134232-196` |

---

## Table of Contents

1. [Requirements Specification](#1-requirements-specification) *(Task 1 — 10 marks with UML)*
2. [UML Diagrams (PlantUML)](#2-uml-diagrams-plantuml) *(Task 2 — 10 marks with Requirements)*
3. [Software Architecture & Justification](#3-software-architecture--justification) *(Task 3 — 5 marks)*
4. [Design Patterns Implementation](#4-design-patterns-implementation) *(Task 4 — 5 marks)*
5. [Working Prototype & Testing Summary](#5-working-prototype--testing-summary) *(Task 5 — 10 marks)*
6. [References](#6-references) *(Final Page)*

---

## 1. Requirements Specification

### 1.1 System Overview & Objectives
Universities manage shared physical assets—**Classrooms**, **Laboratories**, and **Projectors**—across students and lab staff. Manual scheduling via paper registers or informal messages often leads to double-bookings and unclear approval status.

The **University Resource Booking System (URBS)** is a browser-based web application (FastAPI + Jinja2 + SQLite) that centralizes resource browsing, booking requests, conflict prevention, Admin approval/rejection, cancellation, and requester notifications.

**Core Objectives:**
1. Prevent overlapping `APPROVED` reservations on the same resource and time slot.
2. Enforce a deterministic booking lifecycle (`Pending → Approved / Rejected / Cancelled`; `Approved → Cancelled`).
3. Enforce role and ownership rules (`Admin` approves/rejects; only booking owner or `Admin` cancels).
4. Automatically notify booking owners when an Admin approves, rejects, or cancels a reservation.
5. Demonstrate strict Layered Architecture and 4 GoF design patterns (**Factory Method**, **Facade**, **State**, **Observer**).

### 1.2 Stakeholders & User Roles
| Role | Seeded Demo Account(s) | Responsibilities |
|---|---|---|
| **Student (`STUDENT`)** | `student1@bahria.edu.pk` (Sara Khan), `student2@bahria.edu.pk` (Ali Raza) | Sign in (`student123`), browse/filter 3 resource types, submit booking requests (`08:00–18:00`), view/cancel own bookings, view notifications |
| **Faculty (`FACULTY`)** | `faculty1@bahria.edu.pk` (Dr. Tariq Mehmood) | Sign in (`faculty123`), same booking abilities as Student, plus **Faculty Priority** ordering in the Admin queue via `FacultyFirstPriorityStrategy` |
| **Admin / Lab-in-Charge (`ADMIN`)** | `admin1@bahria.edu.pk` (Lab-in-Charge Bilal) | Sign in (`admin123`), add/edit resources via Factory Method, review priority-sorted `PENDING` bookings, approve/reject, cancel any booking |

### 1.3 Functional Requirements (`FR-1` – `FR-7`)
| ID | Requirement | Summary |
|---|---|---|
| **FR-1** | Simulated Role Selection | Switch among seeded demo accounts (`student1`, `student2`, `admin1`) via `POST /login` cookie or `X-User-Id` header. |
| **FR-2** | Browse & Filter Resources | List and filter 3 resource types (**Classroom**, **Laboratory**, **Projector**) instantiated via `ResourceFactoryRegistry`. |
| **FR-3** | Request Booking & Conflict Check | Validate campus hours (`08:00–18:00`), `start < end`, no past dates (`400`); allow back-to-back touching slots; immediately reject slots overlapping an `APPROVED` booking (`409`). |
| **FR-4** | Admin Approval & Conflict Recheck | Admin reviews `PENDING` queue; `approve_booking` rechecks `find_approved_conflicts` before approving (`409` on conflict). |
| **FR-5** | Lifecycle State Enforcement | Enforce `Pending → Approved/Rejected/Cancelled` and `Approved → Cancelled`; illegal transitions return `409 Conflict`. |
| **FR-6** | Requester Notifications | Notify booking owner (`booking.user_id`) on Admin approve, reject, or cancel; emit **0 notifications** on owner self-cancel. |
| **FR-7** | Role & Ownership Enforcement | Only `ADMIN` approves/rejects; only booking owner or `ADMIN` cancels; unauthorized attempts return `403 Forbidden`. |

### 1.4 Non-Functional Requirements (`NFR-1` – `NFR-4`)
- **NFR-1 (Usability):** Core workflows complete in ≤ 3 clicks via clean HTML forms with inline error banners.
- **NFR-2 (Data Integrity):** Zero overlapping `APPROVED` bookings in SQLite (`0` conflicts verified by `pytest`).
- **NFR-3 (Maintainability):** Strict `presentation/ → application/ → infrastructure/` layering with shared stdlib-only `domain/`, verified by automated `grep` checks returning 0 violations.
- **NFR-4 (Data Safety):** 100% parameterized `?` SQL queries, `check_same_thread=False`, and server-side `403` role enforcement.

### 1.5 Scope & Explicit Exclusions
- **Out of Scope:** Real authentication (passwords, hashing, JWT/OAuth), Faculty priority ranking, Add Resource / Availability Toggle UI, mark-as-read/unread badges, email/SMS delivery, and load/timing benchmarks.

---

## 2. UML Diagrams (PlantUML)

All UML diagrams are authored in PlantUML (`docs/uml/*.puml`) and exported as PNGs (`docs/uml/rendered/*.png`).

### 2.1 Use Case Diagram
![Use Case Diagram](uml/rendered/use_case.png)

### 2.2 Class Diagram
![Class Diagram](uml/rendered/class_diagram.png)

### 2.3 Sequence Diagram
![Sequence Diagram](uml/rendered/sequence_diagram.png)

### 2.4 Activity Diagram
![Activity Diagram](uml/rendered/activity_diagram.png)

### 2.5 State Machine Diagram
![State Machine Diagram](uml/rendered/state_machine.png)

---

## 3. Software Architecture & Justification

### 3.1 Chosen Style & Analogy
**Chosen Architectural Style:** **Layered Architecture** — strict top-down call flow `presentation/ → application/ → infrastructure/`, with `domain/` as a **shared pure-Python model package** imported by all three layers while importing nothing from any of them.

**Plain-Language Analogy:** Think of a university administrative office with three vertically stacked floors that all read from the same printed **University Rulebook** (`domain/`). The **Reception Desk** (`presentation/`) renders HTML forms and error banners without touching the filing cabinet. Behind it, the **Office Coordinator** (`application/`) executes each workflow through `BookingFacade` and writes alerts via `DatabaseNotificationObserver` by calling the **Filing Clerks** (`infrastructure/`), who read and write folders in the **SQLite Archive** (`urms.db`).

### 3.2 Architecture Diagram
![Layered Architecture Diagram](uml/rendered/architecture.png)

### 3.3 Justification, Advantages & Honest Limitations
- **Justification:** Every architectural layer maps 1-to-1 to a real folder in `backend/app/`, allowing automated `Select-String` / `grep` verification (`0` violations) and effortless viva walkthroughs. Keeping `domain/` stdlib-only makes unit tests run in milliseconds.
- **Advantages:** Clear separation of concerns, high unit-testability, simple single-language Python + HTML delivery, and clean isolation of SQL queries inside `infrastructure/`.
- **Limitations:** Simple read operations still pass through `Router → Facade → Repository` (light pass-through boilerplate), strict discipline is needed to keep business rules out of routes, and single-file SQLite suits a local university demo rather than high-concurrency campus traffic.

### 3.4 Components, Dependency Rules & Folder Mapping
| Layer / Package | Folder | Responsibility | May Import | May NOT Import |
|---|---|---|---|---|
| **1. Presentation** | `backend/app/presentation/` | FastAPI routers, Jinja2 HTML templates, cookie/`X-User-Id` role helper, `DomainError` → HTTP `400/403/404/409` banner rendering | `application/`, `domain/`, `fastapi`, `jinja2` | `infrastructure/`, `sqlite3` |
| **2. Application** | `backend/app/application/` | `BookingFacade` (sole orchestrator) and `DatabaseNotificationObserver` | `domain/`, `infrastructure/` | `presentation/`, `fastapi`, `jinja2` |
| **3. Infrastructure** | `backend/app/infrastructure/` | `DatabaseConnection` (`check_same_thread=False`) and 4 parameterized SQLite repositories | `domain/`, `sqlite3` | `presentation/`, `application/`, `fastapi` |
| **Shared Domain Model** | `backend/app/domain/` | `User`, `Resource` (+ 3 subclasses), `Booking`, `BookingState`, `ResourceCreator`, `BookingEventSubject`, enums, exceptions | Python stdlib only | `presentation/`, `application/`, `infrastructure/`, `fastapi`, `sqlite3` |
| **Composition Root** | `backend/app/main.py` | `create_app(db_path)`: wires DB, repos, Factory demo seeding, Observer, Facade, routers | All packages | *(Thin wiring only — zero business logic)* |

### 3.5 Communication & Authorization Rules
- **Browser ↔ Presentation:** Plain HTML `<form method="post">` returning `303 See Other` on success, or re-rendering the same template with an inline error banner and exact HTTP `400`/`403`/`404`/`409` status on `DomainError`.
- **Conflict Policy:** `create_booking` immediately rejects slots overlapping an `APPROVED` booking (`409`); `approve_booking` rechecks overlaps before transitioning `PENDING → APPROVED` (`409`). Back-to-back touching slots (`09:00–10:00` and `10:00–11:00`) are allowed.
- **Authorization:** Only `ADMIN` may approve/reject (`403` for Students); only booking owner or `ADMIN` may cancel (`403` for another Student).

---

## 4. Design Patterns Implementation

### 4.1 Factory Method *(Creational)*
- **Problem:** Three resource types (`Classroom`, `Laboratory`, `Projector`) require type-specific validation and subclass instantiation without scattering `if/elif` blocks across `main.py` demo seeding and `ResourceRepository`.
- **Location:** `backend/app/domain/resource_factory.py` (`ResourceCreator`, `ClassroomCreator`, `LaboratoryCreator`, `ProjectorCreator`, `ResourceFactoryRegistry`), `backend/app/infrastructure/resource_repository.py`, and `backend/app/main.py`.

```python
class ResourceCreator(ABC):
    @abstractmethod
    def create_resource(self, id: int | None, name: str, location: str,
                        capacity: int, metadata: str) -> Resource:
        """Validate inputs and return a concrete Resource subclass."""

class LaboratoryCreator(ResourceCreator):
    def create_resource(self, id, name, location, capacity, metadata) -> Laboratory:
        cleaned_name = self._validate_common(name, capacity, "Laboratory workstation count")
        return Laboratory(id=id, name=cleaned_name, resource_type=ResourceType.LABORATORY,
                          location=location.strip(), capacity=capacity, metadata=metadata.strip())

class ResourceFactoryRegistry:
    _CREATORS = {
        ResourceType.CLASSROOM: ClassroomCreator(),
        ResourceType.LABORATORY: LaboratoryCreator(),
        ResourceType.PROJECTOR: ProjectorCreator(),
    }
```

### 4.2 State *(Behavioral)*
- **Problem:** Enforcing strict lifecycle transitions (`Pending → Approved/Rejected/Cancelled`; `Approved → Cancelled`) without brittle `if status == ...` chains or state/status drift.
- **Location:** `backend/app/domain/booking_state.py` (`BookingState`, `PendingState`, `ApprovedState`, `RejectedState`, `CancelledState`, `state_from_status`) and `backend/app/domain/booking.py` (`state` as single source of truth, `status` as read-only `@property`).

```python
class BookingState(ABC):
    status: BookingStatus
    def approve(self, booking: Booking) -> None:
        raise InvalidStateTransitionError(f"Cannot approve a {self.status.value} booking.")
    def reject(self, booking: Booking, reason: str | None) -> None:
        raise InvalidStateTransitionError(f"Cannot reject a {self.status.value} booking.")
    def cancel(self, booking: Booking) -> None:
        raise InvalidStateTransitionError(f"Cannot cancel a {self.status.value} booking.")

class PendingState(BookingState):
    status = BookingStatus.PENDING
    def approve(self, booking: Booking) -> None:
        booking.state = ApprovedState()
    def reject(self, booking: Booking, reason: str | None) -> None:
        booking.rejection_reason = reason.strip() if reason else None
        booking.state = RejectedState()
    def cancel(self, booking: Booking) -> None:
        booking.state = CancelledState()
```

### 4.3 Observer *(Behavioral)*
- **Problem:** Notifying booking owners on Admin approve, reject, or cancel without coupling `domain/` to SQLite or notifying users when they cancel their own bookings.
- **Location:** `backend/app/domain/observer.py` (`BookingEvent`, `BookingObserver`, `BookingEventSubject`) and `backend/app/application/notification_observer.py` (`DatabaseNotificationObserver`).

```python
class BookingEventSubject:
    def __init__(self) -> None:
        self._observers: list[BookingObserver] = []
    def attach(self, observer: BookingObserver) -> None:
        if observer not in self._observers:
            self._observers.append(observer)
    def notify(self, event: BookingEvent) -> None:
        for observer in list(self._observers):
            observer.update(event)

class DatabaseNotificationObserver(BookingObserver):
    def __init__(self, notification_repo: NotificationRepository) -> None:
        self._repo = notification_repo
    def update(self, event: BookingEvent) -> None:
        if (event.status == BookingStatus.CANCELLED
                and event.actor_user_id is not None
                and event.actor_user_id == event.target_user_id):
            return
        self._repo.create(event.target_user_id, event.booking_id, event.message)
```

### 4.4 Facade *(Structural)*
- **Problem:** Web routes should not directly coordinate four SQLite repositories, role authorization, overlap queries, `BookingState` transitions, and `BookingEventSubject` notifications.
- **Location:** `backend/app/application/booking_facade.py` (`BookingFacade` — sole application orchestrator). Domain rules live in `Booking`/`BookingState`; `BookingFacade` only coordinates.

```python
class BookingFacade:
    def approve_booking(self, booking_id: int, admin_user_id: int) -> Booking:
        admin = self._require_admin(admin_user_id)
        booking = self._get_booking_or_raise(booking_id)
        if booking.status == BookingStatus.PENDING:
            conflicts = self._bookings.find_approved_conflicts(
                booking.resource_id, booking.booking_date,
                booking.start_time, booking.end_time, exclude_booking_id=booking.id,
            )
            if conflicts:
                raise BookingConflictError("Cannot approve: another approved booking already occupies this time slot.")
        booking.approve()
        self._bookings.update_status(booking.id, booking.status, None)
        self._subject.notify(BookingEvent(
            booking_id=booking.id, target_user_id=booking.user_id,
            status=booking.status, message=f"Booking #{booking.id} was approved by {admin.name}.",
            actor_user_id=admin.id,
        ))
        return booking
```

### 4.5 Strategy *(Behavioral)*
- **Problem:** Ranking competing pending bookings (`Faculty` before `Student` vs. First-Come-First-Served) should be swappable without rewriting `BookingFacade`.
- **Location:** `backend/app/domain/priority_strategy.py` (`PriorityStrategy`, `FacultyFirstPriorityStrategy`, `FirstComeFirstServedStrategy`), injected into `BookingFacade` in `main.py`.

```python
class FacultyFirstPriorityStrategy(PriorityStrategy):
    def sort_pending(self, bookings: list[Booking], users_by_id: dict[int, User]) -> list[Booking]:
        def sort_key(booking: Booking) -> tuple[int, int]:
            user = users_by_id.get(booking.user_id)
            rank = 0 if user and user.role in (UserRole.FACULTY, UserRole.ADMIN) else 1
            return (rank, booking.id or 0)
        return sorted(bookings, key=sort_key)
```

*(Observer Extensibility Note: `EmailNotificationObserver` in `backend/app/application/email_observer.py` is attached to `BookingEventSubject` alongside `DatabaseNotificationObserver` to simulate outbound email alerts without modifying `BookingFacade`.)*

---

## 5. Working Prototype & Testing Summary

- **Run Command:** `cd backend && .\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --reload` → open `http://127.0.0.1:8000`.
- **Interactive Views:** PBKDF2 password sign-in with HMAC-signed session cookies (`login.html`) + quick role switcher (`base.html`), 3-type resource cards + Admin Add/Edit Resource forms + pre-filled booking form (`resources.html`), student bookings + cancel controls (`my_bookings.html`), priority-sorted Admin approval queue (`FACULTY PRIORITY` badge, `409` conflict banners, and **Approved Schedule** table in `admin_queue.html`), and chronological Observer notifications (`notifications.html`).
- **Automated Test Suite (`pytest`):** **42/42 tests passing** across 9 test modules (including `test_section3_features.py` for PBKDF2/HMAC auth, `PriorityStrategy`, Admin resource CRUD, and `EmailNotificationObserver`) using dynamic `date.today() + timedelta(...)` dates, `follow_redirects=False`, and isolated `tmp_path` databases that never touch `urms.db`.
- **Layering Verification (`Select-String` from `backend/app/`):** `presentation=0`, `application=0`, `infrastructure=0`, `domain=0` forbidden-import matches.
- **Live Demo Rehearsal (`docs/DEMO_SCRIPT.md`):** Verified all 5 walkthrough steps end-to-end against live Uvicorn.

### 5.1 Prototype Screenshots

![Resources Dashboard and Booking Form](screenshots/ui_resources.png)

![Admin Approval Queue with HTTP 409 Conflict Banner and Approved Schedule](screenshots/ui_admin_conflict.png)

![Observer Notifications Feed](screenshots/ui_notifications.png)

---

## 6. References

1. **Python 3.13 & `sqlite3` Standard Library** — Python Software Foundation. https://docs.python.org/3/
2. **FastAPI** — Sebastián Ramírez. MIT License. https://fastapi.tiangolo.com/
3. **Uvicorn** — Encode OSS Ltd. BSD-3-Clause License. https://www.uvicorn.org/
4. **Jinja2 & `python-multipart`** — Pallets Projects / Andrew Dunham. BSD-3-Clause / Apache-2.0. https://jinja.palletsprojects.com/
5. **pytest & httpx** — Automated Python testing & HTTP client for FastAPI `TestClient`. MIT / BSD-3-Clause. https://docs.pytest.org/
6. **PlantUML & Kroki** — Text-to-UML diagramming and PNG rendering. https://plantuml.com/ | https://kroki.io/
7. **Gamma, E., Helm, R., Johnson, R., & Vlissides, J. (1994).** *Design Patterns: Elements of Reusable Object-Oriented Software.* Addison-Wesley.
8. **Microsoft Edge Headless PDF Export** — Used to convert the compiled Markdown/HTML report with embedded PNG diagrams into `docs/REPORT.pdf`.
*(Note: UI styling uses a custom local offline stylesheet at `backend/app/presentation/static/style.css` mounted via FastAPI `StaticFiles`—no external CSS CDN required.)*
