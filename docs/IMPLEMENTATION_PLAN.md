# University Resource Booking System — Solo Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:executing-plans` (plus `superpowers:test-driven-development`, `superpowers:systematic-debugging`, and `superpowers:verification-before-completion`) to implement this plan strictly sequentially, task-by-task. **Explain every piece of code/diagram clearly after writing it** (budgeted 10 minutes per task) so the solo developer can defend every line in the viva. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Deliver a complete, viva-ready University Resource Booking System MVP as a **solo developer** within **6 working days (6–11 Dec 2026 night target; 12 Dec emergency buffer only)**—including requirements, UML diagrams, Layered Architecture, 4 GoF design patterns, working FastAPI + Jinja2 + SQLite prototype, and PDF/DOCX report.

**Architecture:** Top-down **Layered Architecture** (`presentation/ → application/ → infrastructure/`) with `domain/` as a **shared pure-Python model layer** imported by all three layers while importing nothing from them. `BookingFacade` (the Structural Facade and sole orchestrator—no separate `BookingService`) and `DatabaseNotificationObserver` live in `application/`. Server-rendered Jinja2 HTML forms in `presentation/` communicate with `BookingFacade`.

**Tech Stack:** Python 3.13, FastAPI, Uvicorn, Jinja2, `python-multipart`, built-in `sqlite3` (`check_same_thread=False`), Pico.css (or one small `style.css`), pytest, httpx, PlantUML (via Kroki PNG/SVG export), Microsoft Edge headless PDF export (+ Microsoft Word for `.docx` if needed). *(Optional Day 5 polish: HTMX only if ahead of schedule.)*

**Verified Export Route (Task 0.3):** Render `.puml` → PNG via `https://kroki.io/plantuml/png`; convert `docs/REPORT.md` → styled HTML; export PDF via `"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --headless --disable-gpu --no-pdf-header-footer --print-to-pdf=docs\REPORT.pdf file:///.../REPORT.html` (and open HTML in Microsoft Word → Save As `.docx` if DOCX is required).

**Spec:** [ARCHITECTURE.md](file:///c:/CODING/Project/docs/ARCHITECTURE.md) and [architecture.puml](file:///c:/CODING/Project/docs/uml/architecture.puml)

---

## Global Constraints

- **Timeline:** **6 working days (6–11 Dec 2026)** targeting **11 Dec night** as real submission; **12 Dec** is emergency buffer only. Realistic total estimate across Days 1–6 is **~29.0 hours** (including debugging and 10-minute *"explain this piece"* steps). If this total estimate exceeds your available hours across 6–11 Dec, apply the **Cut Ladder** below immediately.
- **Strictly Sequential Solo Workflow:** One developer owns all phases sequentially. Every task includes a **10-minute "explain this piece" step** after completion.
- **Layer Dependency Rule:** Strict `presentation/ → application/ → infrastructure/`, with `domain/` as shared stdlib-only model layer (`presentation/` never imports `infrastructure/` or `sqlite3`; `application/` never imports `presentation/` or `fastapi`; `infrastructure/` never imports `application/`, `presentation/`, or `fastapi`; `domain/` imports none of them).
- **4 Required Patterns:** **Factory Method** (`domain/resource_factory.py` — sole creation path for all resources, seeded in `main.py` composition root via `ResourceFactoryRegistry` and reconstructed in `ResourceRepository`), **Facade** (`application/booking_facade.py` — sole orchestrator, no separate `BookingService`; domain rules live in `Booking`/`BookingState`), **State** (`domain/booking_state.py` — `Booking.state` is the single source of truth with `status` as a `@property`), **Observer** (`domain/observer.py` abstractions + `application/notification_observer.py` subscriber; notifies owner on Admin approve/reject/cancel, emits no notification on owner self-cancel).
- **MVP Scope:** 3 resource types (`Classroom`, `Laboratory`, `Projector`); 2 roles (`Student`, `Admin` — no `Faculty` priority) with 3 seeded users (`student1`, `student2`, `admin1`); plain chronological notifications list (no mark-as-read or unread badge); no Add Resource UI or Availability Toggle UI; simulated login via cookie/`X-User-Id` (real auth out of scope).
- **Conflict & HTML Error Handling Policy:** `create_booking` rejects any slot overlapping an already `APPROVED` booking; `approve_booking` rechecks conflicts before transitioning `PENDING → APPROVED`. Both `BookingConflictError` and `InvalidStateTransitionError` map to **HTTP `409 Conflict`**. Route handlers catch `DomainError` and **re-render the same Jinja2 template with an error banner** while preserving HTTP `400`/`403`/`404`/`409` status codes; any global `DomainError` handler in `main.py` applies only to non-HTML paths.
- **Test Rules:** All tests MUST compute dates dynamically via `date.today() + timedelta(days=...)` (never hardcoded calendar dates), use isolated `:memory:` or pytest `tmp_path` databases (`create_app(str(tmp_path / "test.db"))` — never touching `urms.db`), and `TestClient` integration tests MUST pass **`follow_redirects=False`**.
- **UML Scope:** **Use Case, Class, Sequence** required (+ `architecture.puml`). **Activity** and **State Machine** are optional extras created *only* if the instructor confirms 5 UML diagrams are required.

### Emergency Cut Ladder (Apply in Order if Total Estimate Exceeds Your Available Hours)
1. **Keep Activity & State Machine UML dropped** (unless instructor confirms 5 are mandatory).
2. **Skip optional HTMX polish** on Day 5 (keep plain HTML `<form method="post">` + `303` redirects).
3. **Reduce resource types from 3 to 2** (`Classroom`, `Laboratory` — drop `Projector`, saving ~1.5h across UML, factory, seed, UI, and tests).
4. **Trim `REPORT.md` prose** to concise bullet tables while keeping every required section, code excerpt, UML image, and References page.

## Review Focus (Edge Cases & Failure Modes to Pin With Tests)

1. **Back-to-back non-overlapping slots (`09:00–10:00` and `10:00–11:00`):** Must be ALLOWED (`existing.start < new.end and new.start < existing.end` is false when endpoints touch).
2. **`create_booking` against an already `APPROVED` slot vs. `approve_booking` recheck on competing `PENDING` requests:** Both must FAIL with `BookingConflictError` (HTTP `409`) without mutating booking state.
3. **Illegal state transitions (approving `CANCELLED` or `REJECTED`, rejecting `APPROVED`):** Must FAIL with `InvalidStateTransitionError` (HTTP `409`) without touching SQLite.
4. **Invalid time window (`18:00–19:00`, `11:00–10:00`, `date.today() - timedelta(days=1)`):** Must FAIL with `ValidationError` (HTTP `400`).
5. **Authorization bypass (`student1` trying to approve/reject, or `student2` cancelling `student1`'s booking):** Must FAIL with `UnauthorizedActionError` (HTTP `403`).

---

## Solo Day-by-Day Schedule & Realistic Task Time Estimates (6–11 Dec Target, 12 Dec Emergency Only)

*(Estimates include coding/writing, debugging buffer, and a 10-minute "explain this piece" step per task.)*

| Day | Sequential Tasks | Est. Time | Daily Total |
|---|---|---|---|
| **Day 1 (6 Dec)** | **Task 0.1** Send instructor message & continue (0.25h) → **Task 0.2** Git/folders/`.venv`/PlantUML check (1.25h) → **Task 0.3** Test PDF/DOCX export route on 1 page (0.5h) → **Task 1.1** `docs/REQUIREMENTS.md` (1.75h) | 0.25h + 1.25h + 0.5h + 1.75h | **3.75h** |
| **Day 2 (7 Dec)** | **Task 2.1** `use_case.puml`, `class_diagram.puml` + PNG export (2.0h) → **Task 2.2** `sequence_diagram.puml` + review `architecture.puml` + PNG export (1.25h) → **Task 3.1** Plain dataclasses, enums, exceptions (1.0h) → **Task 2.3 (Evening)** Start `docs/REPORT.md` from finished requirements & UML (0.75h) | 2.0h + 1.25h + 1.0h + 0.75h | **5.0h** *(+1.5h if 5 UML confirmed)* |
| **Day 3 (8 Dec)** | **Task 3.2** `database.py` (`check_same_thread=False`, schema, seed `student1`, `student2`, `admin1`) (1.0h) → **Task 3.3** 4 SQLite repositories (1.75h) → **Task 4.1** `Resource` subclasses + **Factory Method** (`ResourceFactoryRegistry` + `ResourceRepository` hydration) + TDD tests + 15m `DESIGN_PATTERNS.md` (2.0h) | 1.0h + 1.75h + 2.0h | **4.75h** |
| **Day 4 (9 Dec)** | **Task 4.2** `Booking` behavior (`state` source of truth, `status` property) + **State** + TDD tests + 15m `DESIGN_PATTERNS.md` (2.0h) → **Task 4.2b** Sync `class_diagram.puml` with real domain code (0.5h) → **Task 4.3** `Observer` + `DatabaseNotificationObserver` + TDD tests + 15m `DESIGN_PATTERNS.md` (1.5h) → **Task 4.4** **Facade** (`booking_facade.py`, incl. `student2` `403` test) + TDD tests + 15m `DESIGN_PATTERNS.md` (2.25h) | 2.0h + 0.5h + 1.5h + 2.25h | **6.25h** |
| **Day 5 (10 Dec)** | **Task 4.5** Presentation routes + `create_app(db_path)` seeding via `ResourceFactoryRegistry` (`tmp_path` tests, `follow_redirects=False`) (2.25h) → **Task 5.1** `base.html` + CSS + role login bar (1.0h) → **Task 5.2** `resources.html` + `my_bookings.html` (1.5h) → **Task 5.3** `admin_queue.html` + `notifications.html` + optional HTMX (1.5h) → **Task 5.4** Write `docs/DEMO_SCRIPT.md` (0.5h) | 2.25h + 1.0h + 1.5h + 1.5h + 0.5h | **6.75h** |
| **Day 6 (11 Dec) — TARGET SUBMISSION NIGHT** | **Task 6.1** Layering `grep` checks & consistency check (0.75h) → **Task 6.2** Demo rehearsal (0.5h) → **Task 7.1** Final `REPORT.md` assembly & PDF/DOCX export (1.0h) → **Task 7.2** Final test run (`pytest backend/tests -v`) (0.25h) | 0.75h + 0.5h + 1.0h + 0.25h | **2.5h** |
| **Day 7 (12 Dec)** | **Emergency Buffer Only** — emergency fixes, viva Q&A dry-run, final upload check | *Reserve* | — |

**Realistic Total (Days 1–6):** **29.0 hours** (3 UML diagrams) or **30.5 hours** (if 5 UML diagrams confirmed). *If this total exceeds your available hours, apply the Cut Ladder above before starting Phase 2.*

---

## Phase 0: Instructor Message, Repo, Tooling & Export Test *(Day 1 — Est. 2.0h)*

- **Goal:** Send instructor confirmation without blocking, initialize Git and layered folders matching [ARCHITECTURE.md](file:///c:/CODING/Project/docs/ARCHITECTURE.md), install dependencies, verify PlantUML rendering, and test the PDF/DOCX export toolchain on one sample page.
- **Grading Criterion:** Foundation for Working Prototype (10) & UML (10).
- **Definition of Done:** Message sent to instructor, `pytest --version` works, `architecture.puml` renders, and 1-page PDF/DOCX export succeeds.

### Task 0.1: Send Instructor Confirmation Message & Continue *(Est. 0.25h)*
**Files:**
- Modify: `docs/REQUIREMENTS.md` (log replies once received, in Task 1.1 or later)

- [ ] **Step 1:** Send one concise message to the instructor asking: (a) **May I work solo?** (b) **Is the scope reduced?** (c) **Is AI-assisted coding allowed?** (d) **Confirm topic approval, exact demo/viva date, submission method/format, and 3 vs 5 UML diagrams.**
- [ ] **Step 2:** **Do NOT wait blocked**—continue immediately to Task 0.2 under the minimum solo scope.
- [ ] **Step 3 (Fallback Note):** *If the instructor replies that solo work is NOT allowed, immediately join/form a 3-person group and split Phases 3–5 into three vertical slices (`Users/Resources`, `Bookings/State/Facade`, `Approvals/Observer/Report`) while keeping this exact layered architecture.*
- [ ] **Step 4 (Explain this piece — 10 min):** Summarize the minimum-scope assumptions in plain words so you can explain them clearly if asked.

### Task 0.2: Initialize Git, Layered Folders & Python Environment *(Est. 1.25h)*
**Files:**
- Create: `.gitignore`, `backend/requirements.txt`

**Interfaces:**
- Consumes: Folder map in `docs/ARCHITECTURE.md` §6
- Produces: Runnable `backend/.venv` and verified PlantUML render

- [x] **Step 1:** Run `git init`, create `.gitignore` (`backend/.venv/`, `backend/urms.db`, `__pycache__/`, `.pytest_cache/`), and create directories `backend/app/{presentation/templates,application,infrastructure,domain}`, `backend/tests`, `docs/uml/rendered`.
- [x] **Step 2:** Create `backend/requirements.txt` (`fastapi`, `uvicorn`, `jinja2`, `python-multipart`, `pytest`, `httpx`), create `python -m venv backend/.venv`, and install packages (plus debug any PATH/venv issues).
- [x] **Step 3:** Verify `docs/uml/architecture.puml` renders cleanly in VS Code PlantUML preview or PlantUML server.
- [x] **Step 4 (Verification):** Run `backend\.venv\Scripts\python -m pytest --version` and commit initial scaffold.
- [x] **Step 5 (Explain this piece — 10 min):** Walk through what each folder in `backend/app/` is for and why `domain/` sits beside the three layers.

### Task 0.3: Decide & Test PDF/DOCX Export Route on One Page *(Est. 0.5h)*
**Files:**
- Create & Delete (scratch test): temporary 1-page Markdown + sample PNG test in `%TEMP%` (do not commit scratch file)

- [x] **Step 1 (~20 min):** Pick your export tool (**Pandoc** to `.docx`/`.pdf`, OR **VS Code Markdown PDF**, OR **LibreOffice/Word** paste from rendered Markdown), export a 1-page sample Markdown file with one embedded PNG from `architecture.puml`, and inspect the output page to confirm the image renders sharply.
- [x] **Step 2 (10 min):** Record the chosen export command/workflow at the top of `docs/IMPLEMENTATION_PLAN.md` or your notes so Day 6 Task 7.1 takes minutes without surprises.

---

## Phase 1: Requirements Specification (`docs/REQUIREMENTS.md`) *(Day 1 — Est. 1.75h)*

- **Goal:** Complete Task 1 documentation cleanly and freeze MVP scope.
- **Grading Criterion:** Task 1 — Requirements + UML (10 marks).
- **Definition of Done:** `docs/REQUIREMENTS.md` covers overview, 2 roles (`Student`, `Admin`), 3 resource types, `FR-1..FR-7`, non-timing NFRs, and explicit auth-out-of-scope note.

### Task 1.1: Author `docs/REQUIREMENTS.md` *(Est. 1.75h)*
**Files:**
- Create: `docs/REQUIREMENTS.md`

- [x] **Step 1:** Write System Overview, Objectives, and Stakeholders/User Roles (`Student`, `Admin / Lab-in-Charge`).
- [x] **Step 2:** Write `FR-1` through `FR-7` matching `docs/ARCHITECTURE.md` §10 (including `FR-7` role & ownership enforcement), and add an explicit **Out of Scope** section: *Real authentication (passwords, hashing, sessions, JWT), Faculty priority ranking, resource creation/toggling UI, unread notification badges, and email/SMS alerts are out of scope for the solo MVP; simulated roles use 3 seeded demo accounts (`student1`, `student2`, `admin1`) via cookie/`X-User-Id`.*
- [x] **Step 3:** Write non-timing Non-Functional Requirements (`NFR-1` Usability ≤ 3 clicks, `NFR-2` Zero overlapping `APPROVED` bookings, `NFR-3` Strict layering verified by `grep`, `NFR-4` Parameterized `?` SQL + server-side `403` role checks).
- [x] **Step 4 (Verification):** Cross-check `FR-1..FR-7` against `docs/ARCHITECTURE.md` §10; commit `docs/REQUIREMENTS.md`.
- [x] **Step 5 (Explain this piece — 10 min):** Explain each `FR` and why real authentication and timing benchmarks are excluded.

---

## Phase 2: UML Modeling & Initial Report Draft *(Day 2 — Est. 4.0h; +1.5h if 5 UML confirmed)*

- **Goal:** Produce the 3 required UML diagrams (`use_case`, `class_diagram`, `sequence_diagram`) aligned with `ARCHITECTURE.md` and `ResourceFactoryRegistry` seeding, export PNGs, and start `docs/REPORT.md` in the evening.
- **Grading Criterion:** Task 2 — Requirements + UML (10 marks) & Documentation (10 marks).
- **Definition of Done:** Required `.puml` files render to PNGs cleanly, Factory seeding appears in Class and Sequence diagrams, and `docs/REPORT.md` skeleton has Requirements + UML embedded.

### Task 2.1: Use Case & Class Diagrams *(Day 2 AM — Est. 2.0h)*
**Files:**
- Create: `docs/uml/use_case.puml`, `docs/uml/class_diagram.puml`, `docs/uml/rendered/*.png`

- [x] **Step 1:** Create `docs/uml/use_case.puml` with actors `Student` and `Admin / Lab-in-Charge`, and `UC-1..UC-6` (`Select Demo Role`, `Browse Resources`, `Request Booking`, `Cancel Booking`, `Review & Approve/Reject Booking`, `View Notifications`) with `<<include>> Check Slot Conflict`.
- [x] **Step 2:** Create `docs/uml/class_diagram.puml` organized into packages matching our layers:
  - `domain` (shared stdlib-only): `User`, `Resource` + `Classroom`/`Laboratory`/`Projector`, `ResourceCreator` + 3 creators + `ResourceFactoryRegistry`, `Booking` (`state: BookingState` + derived `status` property), `BookingState` + 4 states, `Notification`, `BookingEvent`, `BookingObserver`, `BookingEventSubject`
  - `application`: `BookingFacade` (no `BookingService` and no dependency on `ResourceFactoryRegistry`), `DatabaseNotificationObserver` (implements `BookingObserver`, depends on `NotificationRepository`)
  - `infrastructure`: `UserRepository`, `ResourceRepository` (uses `ResourceFactoryRegistry` to reconstruct rows), `BookingRepository` (rebuilds `Booking` via `state_from_status`), `NotificationRepository`, `DatabaseConnection`
  - Composition root (`main.py` / `create_app`): uses `ResourceFactoryRegistry` + `ResourceRepository` to seed demo resources—showing **Factory Method** is the sole resource creation path
- [x] **Step 3:** Render and export both diagrams to `docs/uml/rendered/` (debug any PlantUML syntax issues); commit.
- [x] **Step 4 (Explain this piece — 10 min):** Trace every arrow in `class_diagram.puml` and explain why `main.py` (`create_app`) and `ResourceRepository` use `ResourceFactoryRegistry` while `BookingFacade` does not.

### Task 2.2: Sequence Diagram *(Day 2 AM — Est. 1.25h)* + Conditional Extras *(+1.5h ONLY if 5 UML required)*
**Files:**
- Create: `docs/uml/sequence_diagram.puml`, `docs/uml/rendered/sequence_diagram.png`, `docs/uml/rendered/architecture.png`
- Conditional Create (only if instructor confirmed 5 required): `docs/uml/activity_diagram.puml`, `docs/uml/state_machine.puml`

- [x] **Step 1:** Create `docs/uml/sequence_diagram.puml` showing:
  - (a) App startup resource seeding in `main.py` (`create_app → ResourceFactoryRegistry.get_creator → ResourceCreator.create_resource → ResourceRepository.create`)
  - (b) `create_booking` (`Browser → BookingRouter → BookingFacade → BookingRepository.find_approved_conflicts → BookingRepository.create`)
  - (c) `approve_booking` (`Browser → BookingRouter → BookingFacade → BookingRepository.find_approved_conflicts → Booking.approve → BookingRepository.update_status → BookingEventSubject.notify → DatabaseNotificationObserver → NotificationRepository.create`)
- [x] **Step 2:** Review `docs/uml/architecture.puml` against `class_diagram.puml` and export PNGs to `docs/uml/rendered/`.
- [x] **Step 3 *(Conditional — Skip unless instructor confirmed 5 required)*:** Create and export `activity_diagram.puml` and `state_machine.puml`.
- [x] **Step 4 (Verification & Commit):** Confirm all PNGs render cleanly; commit.
- [x] **Step 5 (Explain this piece — 10 min):** Narrate the sequence flow from browser click to SQLite write and observer notification.

### Task 2.3: Start `docs/REPORT.md` From Requirements & UML *(Day 2 Evening — Est. 0.75h / ~45 min)*
**Files:**
- Create: `docs/REPORT.md`

- [x] **Step 1 (~35 min):** Create `docs/REPORT.md` with Title/Course Header, Table of Contents, Section 1 (**Requirements** copied/linked cleanly from `docs/REQUIREMENTS.md`), Section 2 (**UML Diagrams** embedding the `docs/uml/rendered/*.png` files), Section 3 (**Architecture** placeholder linked to `ARCHITECTURE.md` + `architecture.png`), Section 4 (**Design Patterns** placeholder), Section 5 (**Prototype & Testing** placeholder), and final **References** placeholder page.
- [x] **Step 2 (Explain this piece — 10 min):** Check report flow matches the 40-mark grading rubric; commit `docs/REPORT.md`.

---

## Phase 3: Plain Data Models & SQLite Infrastructure *(Day 2 PM – Day 3 — Est. 3.75h)*

- **Goal:** Create plain dataclasses (fields only) first, then SQLite connection (`check_same_thread=False`) + 3 seeded users (`student1`, `student2`, `admin1`), then the 4 repositories.
- **Grading Criterion:** Task 3 — Architecture (5 marks) & Task 5 — Prototype (10 marks).
- **Definition of Done:** Plain dataclasses import cleanly with zero framework dependencies, SQLite seeds 3 users cleanly, and repositories pass parameterized SQL smoke checks.

### Task 3.1: Shared Domain Plain Data Classes, Enums & Exceptions *(Day 2 PM — Est. 1.0h — Runs FIRST)*
**Files:**
- Create: `backend/app/domain/enums.py`, `backend/app/domain/exceptions.py`, `backend/app/domain/user.py`, `backend/app/domain/resource.py`, `backend/app/domain/booking.py`, `backend/app/domain/observer.py` (`Notification` & `BookingEvent` dataclasses only)

- [x] **Step 1:** Create `enums.py` (`UserRole`, `ResourceType`, `BookingStatus`) and `exceptions.py` (`DomainError`, `ValidationError`, `NotFoundError`, `UnauthorizedActionError`, `BookingConflictError`, `InvalidStateTransitionError`).
- [x] **Step 2:** Create plain `@dataclass` models (fields only; behavior added in Phase 4): `User`, `Resource`, `Booking`, `Notification`, `BookingEvent`.
- [x] **Step 3 (Verification):** Run `python -c "from app.domain.user import User; from app.domain.resource import Resource; from app.domain.booking import Booking; from app.domain.observer import Notification; print('OK')"` from `backend/`; commit.
- [x] **Step 4 (Explain this piece — 10 min):** Explain why creating plain dataclasses before repositories avoids circular imports.

### Task 3.2: SQLite Database Connection, Schema & User Seeding *(Day 3 AM — Est. 1.0h)*
**Files:**
- Create: `backend/app/infrastructure/database.py`

**Interfaces:**
- Produces: `DatabaseConnection(db_path: str)` using `sqlite3.connect(self.db_path, check_same_thread=False)`, `init_schema()`, `seed_demo_users()` *(demo resources are seeded from `main.py` composition root via `ResourceFactoryRegistry`)*

- [x] **Step 1:** Implement `connect()` with `check_same_thread=False` and `sqlite3.Row`, plus `init_schema()` creating `users`, `resources`, `bookings`, and `notifications` tables.
- [x] **Step 2:** Implement idempotent `seed_demo_users()` inserting **3 demo users**: `student1@bahria.edu.pk` (`Sara Khan`, `STUDENT`), `student2@bahria.edu.pk` (`Ali Raza`, `STUDENT`), and `admin1@bahria.edu.pk` (`Lab-in-Charge Bilal`, `ADMIN`).
- [x] **Step 3 (Verification):** Run `python -c "from app.infrastructure.database import DatabaseConnection; db=DatabaseConnection(':memory:'); db.init_schema(); db.seed_demo_users(); print('DB OK')"` from `backend/`; commit.
- [x] **Step 4 (Explain this piece — 10 min):** Explain why `check_same_thread=False` is required under FastAPI and why demo resources are seeded in `main.py` via `ResourceFactoryRegistry` instead of raw SQL in `database.py`.

### Task 3.3: 4 SQLite Repositories *(Day 3 — Est. 1.75h)*
**Files:**
- Create: `backend/app/infrastructure/user_repository.py`, `backend/app/infrastructure/resource_repository.py`, `backend/app/infrastructure/booking_repository.py`, `backend/app/infrastructure/notification_repository.py`

**Interfaces:**
- Produces: `UserRepository`, `ResourceRepository`, `BookingRepository` (`find_approved_conflicts`, etc.), `NotificationRepository`

- [x] **Step 1:** Implement all 4 repositories using parameterized `?` SQL queries (and debug any row-mapping edge cases).
- [x] **Step 2 (Verification):** Confirm zero `fastapi`/`application`/`presentation` imports inside `infrastructure/`; commit.
- [x] **Step 3 (Explain this piece — 10 min):** Explain the SQL overlap formula `status = 'APPROVED' AND booking_date = ? AND start_time < ? AND end_time > ?` and why `10:00 < 10:00` is false for back-to-back slots.

---

## Phase 4: Domain Patterns, `BookingFacade` & Presentation Routes *(Day 3 PM – Day 5 AM — Est. 10.5h)*

> **Required Sub-Skill:** Follow `superpowers:test-driven-development` — write the failing test first, verify it fails, then implement minimal code to pass. **All tests MUST use `date.today() + timedelta(days=...)`** (never hardcoded dates). After each pattern (Tasks 4.1–4.4), write that pattern's section in `docs/DESIGN_PATTERNS.md` immediately while the code is fresh!

- **Goal:** Implement all 4 GoF patterns, wire Factory seeding, sync `class_diagram.puml`, write `DESIGN_PATTERNS.md` incrementally, build Jinja2-aware FastAPI routes catching `DomainError` cleanly, and verify with `pytest`.
- **Grading Criterion:** Task 4 — Design Patterns (5 marks) & Task 5 — Working Prototype (10 marks).

### Task 4.1: Resource Subclasses, Factory Method & Repository Hydration *(Day 3 PM — Est. 2.0h)*
**Files:**
- Modify: `backend/app/domain/resource.py`, `backend/app/infrastructure/resource_repository.py` (hydrate rows via `ResourceFactoryRegistry`)
- Create: `backend/app/domain/resource_factory.py`, `backend/tests/test_resource_factory.py`, `docs/DESIGN_PATTERNS.md`

- [x] **Step 1:** Write failing unit tests in `test_resource_factory.py` verifying `ClassroomCreator`, `LaboratoryCreator`, `ProjectorCreator` return the right subclass and reject invalid capacity (`<= 0`).
- [x] **Step 2:** Run `pytest backend/tests/test_resource_factory.py -v` and confirm FAIL.
- [x] **Step 3:** Add `Classroom`, `Laboratory`, `Projector` in `resource.py`, implement `ResourceCreator` subclasses and `ResourceFactoryRegistry` in `resource_factory.py`, and wire `resource_repository.py` row reconstruction through `ResourceFactoryRegistry` (with `main.py` seeding demo resources via `ResourceFactoryRegistry` in Task 4.5).
- [x] **Step 4:** Run `pytest backend/tests/test_resource_factory.py -v` and confirm PASS; debug if needed and commit.
- [x] **Step 5 (15 min):** Write the **Factory Method** section of `docs/DESIGN_PATTERNS.md` (name, category, problem, why it fits, exact files/classes, pasted real code).
- [x] **Step 6 (Explain this piece — 10 min):** Explain how `ResourceFactoryRegistry` guarantees neither `BookingFacade` nor `database.py` constructs `Classroom`/`Laboratory`/`Projector` directly.

### Task 4.2: Booking Behavior & State Pattern *(Day 4 AM — Est. 2.0h)*
**Files:**
- Create: `backend/app/domain/booking_state.py`, `backend/tests/test_booking_state.py`
- Modify: `backend/app/domain/booking.py`, `backend/app/infrastructure/booking_repository.py` (rebuild via `state_from_status`), `docs/DESIGN_PATTERNS.md`

- [x] **Step 1:** Write failing tests in `test_booking_state.py` using `date.today() + timedelta(...)` covering valid transitions, illegal transitions (Review Focus #3), `booking.status` reflecting `booking.state.status`, back-to-back touching slots allowed (Review Focus #1), and `08:00–18:00` / past-date validation (Review Focus #4).
- [x] **Step 2:** Run `pytest backend/tests/test_booking_state.py -v` and confirm FAIL.
- [x] **Step 3:** Implement `booking_state.py` (`PendingState`, `ApprovedState`, `RejectedState`, `CancelledState`, `state_from_status`), update `booking.py` so `state: BookingState = field(default_factory=PendingState)` is the single source of truth with `@property def status(self) -> BookingStatus` (plus `validate_time_slot()`, `overlaps_with()`, `approve()`, `reject()`, `cancel()`), and update `booking_repository.py` to rebuild hydrated `Booking` rows using `state=state_from_status(BookingStatus(row["status"]))`.
- [x] **Step 4:** Run `pytest backend/tests/test_booking_state.py -v` and confirm PASS; commit.
- [x] **Step 5 (15 min):** Write the **State** section of `docs/DESIGN_PATTERNS.md`.
- [x] **Step 6 (Explain this piece — 10 min):** Explain why keeping `state` as the single source of truth and `status` as a `@property` prevents state/status drift.

### Task 4.2b: Sync `class_diagram.puml` With Real Domain Code *(Day 4 — Est. 0.5h / 30 min)*
**Files:**
- Modify: `docs/uml/class_diagram.puml`, `docs/uml/rendered/class_diagram.png`

- [x] **Step 1 (20 min):** Diff `docs/uml/class_diagram.puml` against actual classes, fields, and method signatures in `backend/app/domain/` (`user.py`, `resource.py`, `resource_factory.py`, `booking.py`, `booking_state.py`, `observer.py`) and update any drifted names, parameters, or return types; re-export PNG and commit.
- [x] **Step 2 (Explain this piece — 10 min):** Confirm every class and method in the diagram matches code 1-to-1.

### Task 4.3: Observer Abstractions & `DatabaseNotificationObserver` *(Day 4 — Est. 1.5h)*
**Files:**
- Modify: `backend/app/domain/observer.py`, `docs/DESIGN_PATTERNS.md`
- Create: `backend/app/application/notification_observer.py`, `backend/tests/test_observer.py`

- [x] **Step 1:** Write failing tests in `test_observer.py` verifying:
  - `attach`, `detach`, and `notify` invoke `DatabaseNotificationObserver.update(event)` and persist a notification to the **booking owner** (`booking.user_id`) for Admin **approve**, **reject**, and **admin-initiated cancel** events
  - **Owner self-cancel emits 0 notifications** (never notifies the user who cancelled their own booking)
- [x] **Step 2:** Run `pytest backend/tests/test_observer.py -v` and confirm FAIL.
- [x] **Step 3:** Add `BookingObserver` and `BookingEventSubject` to `domain/observer.py`, and implement `DatabaseNotificationObserver` in `application/notification_observer.py`.
- [x] **Step 4:** Run `pytest backend/tests/test_observer.py -v` and confirm PASS; commit.
- [x] **Step 5 (15 min):** Write the **Observer** section of `docs/DESIGN_PATTERNS.md` (explicitly documenting the recipient policy).
- [x] **Step 6 (Explain this piece — 10 min):** Explain why `DatabaseNotificationObserver` lives in `application/` instead of `domain/` and why owner self-cancels emit no notification.

### Task 4.4: `BookingFacade` (Structural Facade & Conflict Rules) *(Day 4 PM — Est. 2.25h)*
**Files:**
- Create: `backend/app/application/booking_facade.py`, `backend/tests/test_booking_facade.py`
- Modify: `docs/DESIGN_PATTERNS.md`

- [x] **Step 1:** Write failing tests in `test_booking_facade.py` using `date.today() + timedelta(days=...)` and an isolated `:memory:` or `tmp_path` SQLite DB:
  - `create_booking` rejects slots overlapping an already `APPROVED` booking (`BookingConflictError`), while allowing competing `PENDING` requests and back-to-back touching slots
  - `approve_booking` rechecks `find_approved_conflicts` and rejects a second competing `PENDING` booking (`BookingConflictError`)
  - Student trying to approve/reject raises `UnauthorizedActionError`
  - **Explicit cross-student test (`test_student_cannot_cancel_another_students_booking`):** `student1` creates booking; `student2` calls `cancel_booking` → raises `UnauthorizedActionError`
  - Admin approve/reject/cancel notify `booking.user_id` via `BookingEventSubject`; owner self-cancel emits **0 notifications**
- [x] **Step 2:** Run `pytest backend/tests/test_booking_facade.py -v` and confirm FAIL.
- [x] **Step 3:** Implement `BookingFacade` in `booking_facade.py` (emitting notification on `cancel_booking` only when `actor.role == UserRole.ADMIN` and `actor.id != booking.user_id`) and debug until all tests pass; commit.
- [x] **Step 4 (15 min):** Write the **Facade** section of `docs/DESIGN_PATTERNS.md`.
- [x] **Step 5 (Explain this piece — 10 min):** Explain the **"Facade vs. domain rules"** split (`Booking`/`BookingState` own rules; `BookingFacade` only coordinates).

### Task 4.5: Presentation Routes, `create_app(db_path)` & API Integration Tests *(Day 5 AM — Est. 2.25h)*
**Files:**
- Create: `backend/app/presentation/dependencies.py`, `backend/app/presentation/auth_routes.py`, `backend/app/presentation/resource_routes.py`, `backend/app/presentation/booking_routes.py`, `backend/app/presentation/notification_routes.py`, `backend/app/main.py`, `backend/tests/test_api_integration.py`

- [x] **Step 1:** Write failing `TestClient` integration tests in `test_api_integration.py` calling **`create_app(str(tmp_path / "test.db"))`** (so tests **never touch `urms.db`**), using `date.today() + timedelta(...)`, `X-User-Id` header, and **`follow_redirects=False`** on every request:
  - Switch demo user (`student1`, `student2`, `admin1`) and list/filter 3 resource types seeded via `ResourceFactoryRegistry`
  - Submit booking → `303` redirect on free slot; `409` with error banner if slot already `APPROVED`
  - Admin approves (`303`) → second competing booking approval returns **`409`** with error banner → Admin rejects (`303`) → illegal approve on `CANCELLED` returns **`409`**
  - Student calling approve/reject returns **`403`** (`test_student_cannot_approve_or_reject_returns_403`)
  - **Explicit cross-student cancel test (`test_student_cancel_other_student_booking_returns_403`):** `student1` creates booking, `student2` posts `/bookings/{id}/cancel` (`follow_redirects=False`) → asserts **`403`** with error banner
  - Owner receives notifications on Admin approve/reject/cancel and **0 notifications** on self-cancel
- [x] **Step 2:** Implement `dependencies.py` (`user_id` cookie or `X-User-Id` header) and the 4 route files so **each route handler catches `DomainError`, maps `ValidationError → 400`, `UnauthorizedActionError → 403`, `NotFoundError → 404`, `BookingConflictError / InvalidStateTransitionError → 409`, and re-renders the same Jinja2 template with an error banner and that HTTP status code**.
- [x] **Step 3:** Implement `main.py` exposing **`create_app(db_path: str = "urms.db") -> FastAPI`** (plus module-level `app = create_app()` for `uvicorn`) that initializes `DatabaseConnection(db_path)`, calls `init_schema()` + `seed_demo_users()`, seeds the 3 demo resources idempotently through **`ResourceFactoryRegistry`** + `ResourceRepository`, attaches `DatabaseNotificationObserver`, builds `BookingFacade`, and adds a **global `DomainError` handler applied ONLY to non-HTML paths** (e.g., `/api/*` or `Accept: application/json`).
- [x] **Step 4:** Run `pytest backend/tests -v` and confirm 100% pass without creating or touching `urms.db`; commit.
- [x] **Step 5 (Explain this piece — 10 min):** Explain `create_app(db_path)` test isolation, why `main.py` seeds resources via `ResourceFactoryRegistry`, and why HTML routes catch `DomainError` locally while tests use `follow_redirects=False`.

---

## Phase 5: Jinja2 HTML Templates, Styling & Demo Script *(Day 5 — Est. 4.5h)*

- **Goal:** Build clean, plain-HTML server-rendered pages using FastAPI + Jinja2 + Pico.css (or one small `style.css`), plus write `docs/DEMO_SCRIPT.md` before Day 6.
- **Grading Criterion:** Task 5 — Working Prototype + Demo (10 marks).
- **Definition of Done:** Every Student (`student1`, `student2`) and Admin (`admin1`) workflow renders cleanly in browser with error banners, and `DEMO_SCRIPT.md` is ready for Day 6 rehearsal.

### Task 5.1: Base Layout, CSS & Demo Role Switcher *(Est. 1.0h)*
**Files:**
- Create: `backend/app/presentation/templates/base.html` (Pico.css CDN or `static/style.css`, nav links, `student1` / `student2` / `admin1` switcher form, error banner)

- [x] **Step 1:** Create `base.html` with role switcher `<form method="post" action="/login">`, navigation links, and `{% if error %}` alert banner.
- [x] **Step 2 (Explain this piece — 10 min):** Explain how `base.html` inheritance keeps every page consistent.

### Task 5.2: Resource Catalog, Booking Form & My Bookings *(Est. 1.5h)*
**Files:**
- Create: `backend/app/presentation/templates/resources.html`, `backend/app/presentation/templates/my_bookings.html`

- [x] **Step 1:** Build `resources.html` (3-type filter + inline Booking Request `<form method="post" action="/bookings">`) and `my_bookings.html` (status badges, rejection reason, Cancel `<form method="post" action="/bookings/{id}/cancel">`).
- [x] **Step 2 (Explain this piece — 10 min):** Trace form submission to `booking_routes.py` and error re-rendering.

### Task 5.3: Admin Queue & Notification List *(Est. 1.5h)*
**Files:**
- Create: `backend/app/presentation/templates/admin_queue.html`, `backend/app/presentation/templates/notifications.html`

- [x] **Step 1:** Build `admin_queue.html` (`Approve` and `Reject` forms with optional reason + `409` conflict banner) and `notifications.html` (plain chronological list—no mark-as-read or unread badge).
- [ ] **Step 2 *(Optional Polish — Skip if behind)*:** Add HTMX `hx-post`/`hx-swap` on cancel/approve forms only if ahead of schedule.
- [x] **Step 3:** Smoke-test all views locally with `uvicorn app.main:create_app --factory --reload` and commit.
- [x] **Step 4 (Explain this piece — 10 min):** Trace Admin approval in the browser through `BookingFacade` to `notifications.html`.

### Task 5.4: Author `docs/DEMO_SCRIPT.md` *(Day 5 Evening — Est. 0.5h)*
**Files:**
- Create: `docs/DEMO_SCRIPT.md`

- [x] **Step 1:** Write a crisp 5-minute demo script covering `student1` + `student2` competing bookings, `student2` trying to cancel `student1`'s booking (`403` banner), `admin1` approving #1 → getting `409` on #2 → rejecting #2, and `student1` viewing Observer notifications + cancelling #1 to free the slot; commit.
- [x] **Step 2 (Explain this piece — 10 min):** Walk through the script mentally against `FR-1..FR-7`.

---

## Phase 6 & Phase 7: Day 6 Verification, Demo Rehearsal, Report Assembly/Export & Final Run *(Day 6 ONLY — Est. 2.5h; Day 7 Emergency Buffer)*

> **Required Sub-Skill:** Use `superpowers:verification-before-completion`. **Day 6 contains ONLY:** (1) layering grep checks, (2) consistency check, (3) demo rehearsal, (4) report assembly and export, and (5) final test run.

### Task 6.1: Layering `grep` Checks & Consistency Check *(Day 6 — Est. 0.75h)*
**Files:**
- Verify (fix only if drift found): `docs/uml/*.puml`, `docs/ARCHITECTURE.md`, `backend/app/**`

- [x] **Layering `grep` Checks (run from `backend/app/`):**
  - `Select-String -Path presentation/*.py -Pattern "infrastructure|sqlite3"` → **0 matches**
  - `Select-String -Path application/*.py -Pattern "presentation|fastapi|jinja2"` → **0 matches**
  - `Select-String -Path infrastructure/*.py -Pattern "presentation|application|fastapi|jinja2"` → **0 matches**
  - `Select-String -Path domain/*.py -Pattern "presentation|application|infrastructure|fastapi|jinja2|sqlite3"` → **0 matches**
- [x] **Consistency Check:** Verify `class_diagram.puml` (synced in Task 4.2b), `sequence_diagram.puml`, `architecture.puml`, `DESIGN_PATTERNS.md`, and `REQUIREMENTS.md` match the real code 1-to-1 (including `DatabaseNotificationObserver` in `application/`, `BookingFacade` with no `BookingService`, and `ResourceFactoryRegistry` as sole resource creator).

### Task 6.2: Live Demo Rehearsal *(Day 6 — Est. 0.5h)*
- [x] **Step 1:** Start `uvicorn app.main:create_app --factory --reload` from `backend/` and execute every step of `docs/DEMO_SCRIPT.md` end-to-end in the browser without errors.

### Task 7.1: Final `docs/REPORT.md` Assembly & PDF/DOCX Export *(Day 6 — Est. 1.0h)*
**Files:**
- Modify: `docs/REPORT.md` (already started in Task 2.3; `DESIGN_PATTERNS.md` already written in Phase 4)
- Create: `docs/REPORT.pdf` and/or `docs/REPORT.docx`

- [x] **Step 1:** Assemble remaining sections into `docs/REPORT.md`: Architecture + Justification (`ARCHITECTURE.md`), Design Patterns (`DESIGN_PATTERNS.md`), Prototype & Testing Summary, and **References** as the **final page** (citing FastAPI, Uvicorn, Jinja2, `python-multipart`, SQLite/Python, Pico.css, pytest/httpx, PlantUML, and AI disclosure if applicable).
- [x] **Step 2:** Export `docs/REPORT.md` to **`docs/REPORT.pdf`** / **`docs/REPORT.docx`** using the route verified in Task 0.3, and visually confirm all embedded UML PNGs render cleanly and **References** is last.

### Task 7.2: Final Test Run *(Day 6 Night — Est. 0.25h)*
- [x] **Step 1:** Run `pytest backend/tests -v` after all final document/report edits and confirm 100% pass with zero skipped tests. Package final submission archive (keeping **12 Dec** solely as emergency buffer).

---

## Solo Viva Prep Guide (You Must Explain Every Line & Pattern)

### 30-Second Viva Answers — Per Layer
- **`presentation/` (FastAPI + Jinja2):** *"This is the Reception Desk. It renders Jinja2 HTML pages, reads form inputs and the simulated demo user (`user_id` cookie or `X-User-Id`), calls one method on `BookingFacade`, and catches `DomainError` to re-render the page with an error banner and exact HTTP `400/403/404/409` status. It never imports `sqlite3` or writes SQL."*
- **`application/` (`BookingFacade` & `DatabaseNotificationObserver`):** *"This layer coordinates complete use cases. `BookingFacade` verifies roles, checks conflicts, triggers `BookingState` transitions, saves via repositories, and notifies observers. `DatabaseNotificationObserver` lives here too so it can call `NotificationRepository` without polluting the pure domain."*
- **`infrastructure/` (`database.py` & Repositories):** *"This is the database layer. It opens SQLite with `check_same_thread=False`, creates the schema, seeds `student1`, `student2`, and `admin1`, runs parameterized `?` SQL queries, and rebuilds `Resource` rows via `ResourceFactoryRegistry` and `Booking` rows via `state_from_status`."*
- **`domain/` (Shared Model Layer — stdlib only):** *"This is our shared pure-Python rulebook. Every other layer imports models like `User`, `Resource`, `Booking`, and `BookingState` from here, while `domain/` imports zero external libraries like FastAPI or SQLite—making it completely framework-independent and fast to test."*

### 30-Second Viva Answers — Per Pattern
- **Factory Method (Creational — `domain/resource_factory.py`):** *"`ResourceFactoryRegistry` and the `ResourceCreator` subclasses (`ClassroomCreator`, `LaboratoryCreator`, `ProjectorCreator`) are the single creation point for all resources—used by `main.py` (`create_app`) to seed demo resources and by `ResourceRepository` to reconstruct rows—so type-specific validation never scatters into `if/elif` chains or `BookingFacade`."*
- **Facade (Structural — `application/booking_facade.py`):** *"`BookingFacade` gives our FastAPI routes one clean door with methods like `create_booking` and `approve_booking`, hiding the coordination of four repositories, `BookingState`, and `BookingEventSubject`. **Facade vs. rules:** domain rules (time bounds, overlap checks, state transitions) live inside `Booking` and `BookingState`; `BookingFacade` only coordinates."*
- **State (Behavioral — `domain/booking_state.py`):** *"Rather than fragile `if status == ...` chains, `Booking.state` holds a `PendingState`, `ApprovedState`, `RejectedState`, or `CancelledState` object as the single source of truth, with `status` exposed as a read-only `@property`. Illegal moves like approving a cancelled booking immediately raise `InvalidStateTransitionError` (`409 Conflict`)."*
- **Observer (Behavioral — `domain/observer.py` & `application/notification_observer.py`):** *"When an Admin approves, rejects, or cancels a booking, `BookingEventSubject` notifies `DatabaseNotificationObserver`, which writes a notification row for the booking owner (`booking.user_id`). Owner self-cancellations emit no notification—keeping notification logic decoupled from `Booking`."*

### Likely Solo Viva Follow-Up Questions
1. *"Show me your overlap check—why are `09:00–10:00` and `10:00–11:00` allowed?"* → `existing.start < new.end and new.start < existing.end` (`09:00 < 11:00` is true, `10:00 < 10:00` is false).
2. *"Why do both `create_booking` and `approve_booking` check `find_approved_conflicts`?"* → `create_booking` blocks requests onto already-approved slots immediately (`409`), while `approve_booking` rechecks right before approval in case two `PENDING` bookings competed for the same slot.
3. *"Why did you pass `check_same_thread=False` to SQLite?"* → FastAPI runs synchronous routes in a worker threadpool, so SQLite raises a thread-affinity error unless `check_same_thread=False` is set.
4. *"Why do `BookingConflictError` and `InvalidStateTransitionError` both return HTTP `409`?"* → Both represent a conflict with the server's current resource or booking lifecycle state rather than malformed input (`400`).
