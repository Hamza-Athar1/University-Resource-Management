# University Resource Booking System (URBS)

**Course:** Software Design & Architecture Lab (Fall 2026) — Bahria University, Islamabad Campus  
**Instructor:** Aima Zahoor  
**Group Members:**
- **Ameer Hamza Athar** (`01-134232-040`)
- **Aryan Akram** (`01-134232-113`)
- **Muhammad Ahmed** (`01-134232-196`)

**Architecture:** Strict Layered Architecture (`presentation/ → application/ → infrastructure/`, with `domain/` as a shared stdlib-only model package)  
**Design Patterns (5 GoF):** **Factory Method** (Creational), **Facade** (Structural), **State** (Behavioral), **Observer** (Behavioral — DB + Email), **Strategy** (Behavioral — Faculty Priority)  
**Stack:** Python 3.13, FastAPI, Uvicorn, Jinja2, SQLite (`check_same_thread=False`), offline local CSS (`static/style.css`), `pytest`, PlantUML

---

## Quick Start (Run Locally)

From `backend/`:

```powershell
# 1. Create and activate virtual environment (first time only)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Start the web server (auto-creates urms.db, seeds 3 demo users and 3 Factory resources)
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --reload
```

Open **http://127.0.0.1:8000** in your browser.

### Seeded Demo Accounts (PBKDF2 Password Auth + HMAC Signed Sessions)
- **Sara Khan** (`student1@bahria.edu.pk` / `student123`, `STUDENT`)
- **Ali Raza** (`student2@bahria.edu.pk` / `student123`, `STUDENT`)
- **Dr. Tariq Mehmood** (`faculty1@bahria.edu.pk` / `faculty123`, `FACULTY`)
- **Lab-in-Charge Bilal** (`admin1@bahria.edu.pk` / `admin123`, `ADMIN`)

---

## Run Tests & Layering Verification

From `backend/`:

```powershell
# Run all 42 unit & integration tests (isolated tmp_path / :memory: DBs; never touches urms.db)
.\.venv\Scripts\python.exe -m pytest -v
```

From `backend/app/` (prove strict Layered Architecture — all 4 commands return **0 matches**):

```powershell
Select-String -Path presentation/*.py -Pattern "infrastructure|sqlite3"
Select-String -Path application/*.py -Pattern "presentation|fastapi|jinja2"
Select-String -Path infrastructure/*.py -Pattern "presentation|application|fastapi|jinja2"
Select-String -Path domain/*.py -Pattern "presentation|application|infrastructure|fastapi|jinja2|sqlite3"
```

---

## Deliverables & Documentation

- **Final Submission Report (PDF):** `docs/REPORT.pdf` (source: `docs/REPORT.md`)
- **Requirements Specification:** `docs/REQUIREMENTS.md`
- **Architecture Single Source of Truth:** `docs/ARCHITECTURE.md`
- **Design Patterns Write-Up:** `docs/DESIGN_PATTERNS.md`
- **5-Minute Viva Demo Script:** `docs/DEMO_SCRIPT.md`
- **Implementation Plan & Viva Prep:** `docs/IMPLEMENTATION_PLAN.md`
- **UML & Architecture Diagrams (PlantUML + PNGs):** `docs/uml/` (`use_case`, `class_diagram`, `sequence_diagram`, `activity_diagram`, `state_machine`, `architecture`)
