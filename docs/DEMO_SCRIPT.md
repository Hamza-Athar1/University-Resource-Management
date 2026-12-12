# 5-Minute Live Demo Script — University Resource Booking System (URBS)

> **Purpose:** Step-by-step walkthrough for the viva examiner proving all 7 Functional Requirements (`FR-1`–`FR-7`), Layered Architecture, and all 4 GoF Design Patterns (**Factory Method**, **Facade**, **State**, **Observer**).

---

## Pre-Demo Launch (30 seconds)

From `c:\CODING\Project\backend`:

```powershell
# Optional: remove urms.db for a clean fresh demo state
Remove-Item urms.db -ErrorAction SilentlyContinue

# Start FastAPI + Jinja2 server
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --reload
```

Open **http://127.0.0.1:8000** in your browser.

---

## Step-by-Step Walkthrough (~4.5 minutes)

### Step 1 — Password Login, Browse & Admin Factory Resource CRUD (`FR-1`, `FR-2`, **Factory Method**)
1. Open **Sign In** (`/login`) to show PBKDF2-SHA256 password verification (`student1@bahria.edu.pk` / `student123`) setting an HMAC-signed `session_token` cookie (or use the quick Role switcher in the top bar for speed).
2. Click **Classroom**, **Laboratory**, **Projector**, and **All Resources** in the filter bar (`Room 101`, `CS Lab 1`, `Epson Projector 1`). Notice the booking date defaults to **tomorrow**.
3. *(Optional Admin showcase)* Switch to **Lab-in-Charge Bilal (`ADMIN`)** to show the Admin-only **Add New Resource** and **Edit Resource** forms powered by `ResourceFactoryRegistry`.

### Step 2 — Competing Student & Faculty Bookings (`FR-3`, **Facade**, **Strategy**)
1. As **Sara Khan (`student1`)**, submit a booking for **CS Lab 1**, **tomorrow**, **`10:00–12:00`**, purpose `"SDA Lab Practice"` → green success banner on **My Bookings** (`PENDING`).
2. Switch to **Dr. Tariq Mehmood (`faculty1`, `FACULTY`)** and submit a competing booking for **CS Lab 1**, **tomorrow**, **`11:00–13:00`**, purpose `"Faculty Lecture"` → allowed as `PENDING` (**Booking #2**).
3. *(Optional validation check)* Submitting `18:00–19:00` or yesterday's date re-renders `resources.html` with a red `400 Bad Request` error banner (`Booking.validate_time_slot()`).

### Step 3 — Cross-Student Ownership Check (`FR-7`, `403 Forbidden`)
1. While still logged in as **Ali Raza (`student2`)**, demonstrate ownership protection (either by showing Ali only sees his own bookings on **My Bookings**, or running `pytest tests/test_api_integration.py::test_student_cancel_other_student_booking_returns_403 -v` in terminal to prove `POST /bookings/1/cancel` as `student2` returns **`403 Forbidden`** with `"Only the booking owner or an Admin can cancel this booking."`).

### Step 4 — Admin Priority Queue, Approved Schedule, `409` Conflict & Rejection (`FR-4`, `FR-5`, **Strategy**, **State**, **Observer**)
1. Switch user to **Lab-in-Charge Bilal (`admin1`)** — open **Admin Queue** (`/admin`).
2. Point out that **Booking #2 (Dr. Tariq Mehmood)** appears **above** **Booking #1 (Sara Khan)** with a purple **`FACULTY PRIORITY`** badge (`FacultyFirstPriorityStrategy`), even though Sara submitted first!
3. Click **Approve** on **Booking #2** (`11:00–13:00`):
   - *Expected:* Green success banner, Booking #2 moves into the **Approved Schedule** table right underneath, and both `DatabaseNotificationObserver` and `EmailNotificationObserver` notify Dr. Tariq.
4. Now click **Approve** on **Booking #1** (`10:00–12:00`):
   - *Expected:* Red **`409 Conflict`** error banner (`"Cannot approve: another approved booking already occupies this time slot."`), with the conflicting Booking #2 visibly listed right below in **Approved Schedule**.
5. Enter reason `"Slot allocated to faculty"` in Booking #1's reject box and click **Reject** (`PendingState → RejectedState`).

### Step 5 — Observer Notifications & Owner Self-Cancel Frees the Slot (`FR-5`, `FR-6`, **Observer**, **State**)
1. Switch user to **Ali Raza (`student2`)** → open **Notifications** (`/notifications`): shows `"Booking #2 was rejected by Lab-in-Charge Bilal. Reason: Slot already allocated"`.
2. Switch user to **Sara Khan (`student1`)** → open **Notifications**: shows `"Booking #1 was approved by Lab-in-Charge Bilal."`
3. Open **My Bookings** → click **Cancel** on **Booking #1** (`ApprovedState → CancelledState`):
   - *Expected:* Status badge changes to `CANCELLED`, Cancel button disappears, and opening **Notifications** confirms **0 new notifications** were added for Sara's own self-cancel.
4. Go back to **Resources** and submit a new booking for **CS Lab 1**, **tomorrow**, **`10:00–12:00`** (or back-to-back `12:00–13:00`):
   - *Expected:* Succeeds cleanly (`303`), proving cancelling freed the slot.

---

## Closing Proof (30 seconds)
Run the automated test suite and layering checks in terminal:
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
Show all tests green (`42 passed`) with isolated `tmp_path` test databases.
