# Software Requirements Specification — University Resource Booking System (Solo MVP)

> **Course:** Software Design & Architecture Lab — Bahria University Islamabad (Fall 2026)  
> **Topic:** University Resource Booking System (URBS)  
> **Developer:** Solo | **Target Completion:** 11 Dec 2026 (12 Dec Emergency Buffer Only)  
> **Instructor Confirmation Log (Task 0.1):** *Pending instructor reply on solo permission, reduced scope, AI-assisted coding policy, demo/viva slot, submission format, and 3-vs-5 UML diagrams.*

---

## 1. System Overview & Objectives

### System Overview
Universities manage shared physical assets—such as **Classrooms**, **Laboratories**, and **Projectors**—across students, instructors, and lab staff. Manual reservation via paper registers or informal messages frequently causes double-bookings, unclear approval status, and wasted time checking whether a room or projector is free.

The **University Resource Booking System (URBS)** is a lightweight, browser-based web application (FastAPI + Jinja2 + SQLite) that centralizes resource discovery, reservation requests, conflict prevention, administrative approval/rejection, cancellation, and requester notifications.

### Core Objectives
1. **Prevent double-bookings:** Guarantee that no two `APPROVED` reservations overlap on the same resource and time window.
2. **Enforce a clear booking lifecycle:** Track every reservation deterministically through `Pending → Approved / Rejected / Cancelled` (and `Approved → Cancelled`).
3. **Keep approval and cancellation fair and controlled:** Allow only Admins to approve/reject requests, and only the booking owner or an Admin to cancel a booking.
4. **Inform requesters automatically:** Notify a booking's owner whenever an Admin approves, rejects, or cancels their reservation.
5. **Demonstrate clean architecture and GoF design patterns:** Implement strict Layered Architecture (`presentation/ → application/ → infrastructure/` + shared stdlib-only `domain/`) and 4 GoF patterns (**Factory Method**, **Facade**, **State**, **Observer**).

---

## 2. Stakeholders & User Roles

| Stakeholder / Role | Description | Key Responsibilities in URBS |
|---|---|---|
| **Student** (`STUDENT`) | University student needing campus rooms or AV equipment for study sessions, presentations, or lab practice | Switch to demo Student account (`student1` or `student2`), browse/filter resources, submit booking requests within campus hours, view and cancel own bookings, view notifications |
| **Admin / Lab-in-Charge** (`ADMIN`) | University staff member managing lab/room schedules and equipment reservations | Switch to demo Admin account (`admin1`), review `PENDING` booking requests, approve non-conflicting requests, reject requests with an optional reason, cancel bookings when needed |
| **Course Instructor / Evaluator** *(External Stakeholder)* | Lab supervisor grading requirements, UML, architecture, patterns, prototype, and viva | Reviews consistency across documentation, diagrams, tests, and working prototype |

### Seeded Demo Accounts *(ASSUMPTION — Real Auth Out of Scope)*
- `student1@bahria.edu.pk` — **Sara Khan** (`STUDENT`)
- `student2@bahria.edu.pk` — **Ali Raza** (`STUDENT`)
- `admin1@bahria.edu.pk` — **Lab-in-Charge Bilal** (`ADMIN`)

---

## 3. Functional Requirements (`FR-1` to `FR-7`)

*(Every `FR` ID below maps 1-to-1 to the Traceability Matrix in [ARCHITECTURE.md](file:///c:/CODING/Project/docs/ARCHITECTURE.md) §10.)*

| ID | Requirement | Acceptance Criteria |
|---|---|---|
| **FR-1** | **Simulated Role Selection** | Users can select one of the 3 seeded demo accounts (`student1`, `student2`, `admin1`) via the login bar (`POST /login` sets a `user_id` cookie; API tests may pass `X-User-Id`). The active user and role are displayed on every page. |
| **FR-2** | **Browse & Filter Resources (3 Types)** | Users can view all seeded university resources across **3 types** (**Classroom**, **Laboratory**, **Projector**) and filter by resource type. All resource instances are created via `ResourceFactoryRegistry` (Factory Method). |
| **FR-3** | **Submit Booking Request & Immediate Conflict Check** | Any user can request a booking for a resource by providing date, start time, end time, and purpose. Requests must fall within campus hours (`08:00–18:00`), have `start_time < end_time`, and not be in the past (else HTTP `400`). If the requested slot overlaps an **already `APPROVED`** booking on that resource, the system immediately rejects the request with HTTP `409 Conflict`. Back-to-back touching slots (e.g., `09:00–10:00` and `10:00–11:00`) are allowed. Multiple `PENDING` requests on an unapproved slot are allowed. |
| **FR-4** | **Admin Approval & Conflict Recheck** | An Admin can view all `PENDING` bookings and approve a request. Immediately before transitioning `PENDING → APPROVED`, the system rechecks `find_approved_conflicts(...)`. If a competing booking was already approved for an overlapping slot, approval fails with HTTP `409 Conflict` and leaves the booking `PENDING`. |
| **FR-5** | **Booking Lifecycle State Enforcement** | Every booking starts in `PENDING` state and only allows legal transitions: `PENDING → APPROVED`, `PENDING → REJECTED` (with optional reason), `PENDING → CANCELLED`, and `APPROVED → CANCELLED`. `REJECTED` and `CANCELLED` are terminal states. Any illegal transition (e.g., approving a `CANCELLED` booking or rejecting an `APPROVED` booking) raises `InvalidStateTransitionError` and returns HTTP `409 Conflict` without modifying the database. |
| **FR-6** | **Requester Notifications (Observer)** | Whenever an Admin approves, rejects, or cancels a booking, the system automatically creates an in-app notification for the **booking owner** (`booking.user_id`) and displays it in a plain chronological list on `/notifications`. When a booking owner cancels their own booking, **no notification** is created. |
| **FR-7** | **Role & Ownership Enforcement** | Only an `ADMIN` may approve or reject bookings; a `STUDENT` attempting either receives HTTP `403 Forbidden`. Only the **booking owner** or an `ADMIN` may cancel a booking; another student (e.g., `student2` attempting to cancel `student1`'s booking) receives HTTP `403 Forbidden`. |

---

## 4. Non-Functional Requirements (`NFR-1` to `NFR-4`)

| ID | Category | Measurable Requirement & Verification |
|---|---|---|
| **NFR-1** | **Usability** | Every core user workflow (request a booking, approve/reject a booking, cancel a booking, view notifications) completes in **≤ 3 clicks** using plain HTML forms with clear inline error banners on HTTP `400`/`403`/`404`/`409`. |
| **NFR-2** | **Data Integrity** | Zero overlapping `APPROVED` bookings can exist in SQLite for the same resource and date/time range (`0` conflicts verified by automated `pytest` unit and integration suites). |
| **NFR-3** | **Maintainability & Architectural Compliance** | Codebase strictly enforces `presentation/ → application/ → infrastructure/` with `domain/` as a shared stdlib-only model layer, verified by automated `Select-String` / `grep` import checks returning **0 violations** in Phase 6. |
| **NFR-4** | **Data Safety & Authorization** | 100% of SQLite queries use parameterized `?` placeholders (no string interpolation), SQLite opens with `check_same_thread=False`, and all privileged/owner-only actions enforce server-side checks returning HTTP `403`. |

---

## 5. Scope, Major Features & Explicit Exclusions

### In Scope (Solo MVP Major Features)
- Demo role switcher (`student1`, `student2`, `admin1`) via cookie / `X-User-Id`
- Resource catalog with 3 seeded resource types (**Classroom**, **Laboratory**, **Projector**) and type filter
- Booking request form with campus-hour validation (`08:00–18:00`), past-date rejection, back-to-back slot support, and immediate `APPROVED`-conflict blocking
- Student "My Bookings" view with status badges, rejection reasons, and Cancel action
- Admin "Pending Queue" view with Approve (with conflict recheck) and Reject (with optional reason) actions
- Plain chronological Notifications page populated automatically via the Observer pattern
- Persistent local SQLite storage (`urms.db`) and isolated `tmp_path` test databases

### Out of Scope (Explicit Exclusions for 6-Day Solo MVP)
- **Real authentication:** Passwords, password hashing, user registration, login sessions, and JWT/OAuth are explicitly out of scope; simulated roles use seeded demo accounts via cookie/`X-User-Id`.
- **Faculty role & priority queue ranking:** Deferred to keep solo scope minimal (`Student` and `Admin` only).
- **Resource management UI:** Add Resource screen and Availability Toggle UI are excluded (resources are seeded cleanly through `ResourceFactoryRegistry` at startup).
- **Notification polish:** Mark-as-read buttons, `mark_read` endpoints, unread counter badges, and email/SMS delivery are excluded.
- **Additional resource types & recurring bookings:** `SeminarRoom` and recurring weekly series are excluded.
- **Performance/load benchmarking:** Large-scale seeding (e.g., 500-booking stress tests) and latency benchmarks are excluded.
