# University Resource Booking System (URBS) — Project Report

**Course:** Software Design & Architecture Lab (Fall 2026)  
**Institution:** Bahria University Islamabad  
**Student:** Hamza Athar *(Solo Submission)*  
**Submission Target:** 11 Dec 2026 *(Official Deadline: 12 Dec 2026)*  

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

*(Sourced from `docs/REQUIREMENTS.md`.)*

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
| **Student (`STUDENT`)** | `student1@bahria.edu.pk` (Sara Khan), `student2@bahria.edu.pk` (Ali Raza) | Select demo role, browse/filter 3 resource types, submit booking requests (`08:00–18:00`), view/cancel own bookings, view notifications |
| **Admin / Lab-in-Charge (`ADMIN`)** | `admin1@bahria.edu.pk` (Lab-in-Charge Bilal) | Review `PENDING` bookings, approve non-conflicting requests, reject with optional reason, cancel any booking |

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

*(Conditional Note: Activity and State Machine diagrams will be added here only if the instructor confirms 5 UML diagrams are required.)*

---

## 3. Software Architecture & Justification

*(To be assembled on Day 6 from `docs/ARCHITECTURE.md`.)*

![Layered Architecture Diagram](uml/rendered/architecture.png)

> **[PLACEHOLDER — Day 6 Task 7.1]:** Paste Chosen Style, Analogy, Justification, Advantages & Limitations, Layer Dependency Rules, Communication Rules, and Folder Mapping from `docs/ARCHITECTURE.md`.

---

## 4. Design Patterns Implementation

*(To be assembled on Day 6 from `docs/DESIGN_PATTERNS.md`, written incrementally during Tasks 4.1–4.4.)*

> **[PLACEHOLDER — Day 6 Task 7.1]:** Paste **Factory Method** (Creational), **Facade** (Structural), **State** (Behavioral), and **Observer** (Behavioral) write-ups with real code excerpts from `backend/app/`.

---

## 5. Working Prototype & Testing Summary

> **[PLACEHOLDER — Day 6 Task 7.1]:** Add screenshots/walkthrough from `docs/DEMO_SCRIPT.md`, `pytest` pass summary, and Phase 6 layering `grep` verification output.

---

## 6. References

> **[PLACEHOLDER — Day 6 Task 7.1]:** Final References page citing Python 3.13 & `sqlite3`, FastAPI, Uvicorn, Jinja2 & `python-multipart`, Pico.css (or `style.css`), `pytest` & `httpx`, PlantUML / Kroki, Microsoft Edge headless PDF export, and AI-assistance disclosure (if applicable per instructor guidance).
