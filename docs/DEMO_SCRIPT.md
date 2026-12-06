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

### Step 1 — Browse & Filter Factory-Seeded Resources (`FR-1`, `FR-2`, **Factory Method**)
1. Confirm the top bar shows **Sara Khan (STUDENT)** (`student1`) as the active demo user and notice **Admin Queue** is hidden from Students.
2. Click **Classroom**, **Laboratory**, **Projector**, and **All** in the filter bar to show the 3 resource types (`Room 101`, `CS Lab 1`, `Epson Projector 1`).
3. *Talking point:* All 3 resources were seeded at startup in `main.py` via `ResourceFactoryRegistry` and hydrated as concrete subclasses (`Classroom`, `Laboratory`, `Projector`) in `ResourceRepository`.

### Step 2 — Submit Competing Bookings & Back-to-Back Rule (`FR-3`, **Facade**)
1. As **Sara Khan (`student1`)**, submit a booking for **CS Lab 1**, **tomorrow**, **`10:00–12:00`**, purpose `"SDA Lab Practice"`.
   - *Expected:* Redirects (`303`) to **My Bookings** showing **Booking #1** with a yellow `PENDING` badge.
2. Switch user in the top-right bar to **Ali Raza (`student2`)** (`POST /login` → `303`).
3. On **Resources**, submit a competing booking for **CS Lab 1**, **tomorrow**, **`11:00–13:00`**, purpose `"AI Project Study"`.
   - *Expected:* Allowed as `PENDING` (**Booking #2**) because Booking #1 is not yet `APPROVED`.
4. Also show validation if asked: trying `18:00–19:00` or yesterday's date re-renders `resources.html` with a red `400 Bad Request` error banner (`Booking.validate_time_slot()`).

### Step 3 — Cross-Student Ownership Check (`FR-7`, `403 Forbidden`)
1. While still logged in as **Ali Raza (`student2`)**, demonstrate ownership protection (either by showing Ali only sees his own bookings on **My Bookings**, or running `pytest tests/test_api_integration.py::test_student_cancel_other_student_booking_returns_403 -v` in terminal to prove `POST /bookings/1/cancel` as `student2` returns **`403 Forbidden`** with `"Only the booking owner or an Admin can cancel this booking."`).

### Step 4 — Admin Approval, Conflict Recheck & Rejection (`FR-4`, `FR-5`, **State**, **Observer**)
1. Switch user to **Lab-in-Charge Bilal (`admin1`)** — notice **Admin Queue** now appears in the navbar.
2. Open **Admin Queue** (`/admin`): both **Booking #1** (Sara) and **Booking #2** (Ali) appear as `PENDING`.
3. Click **Approve** on **Booking #1** (`10:00–12:00`):
   - *Expected:* Transitions `PendingState → ApprovedState`, removes #1 from Pending Queue, and notifies Sara via `DatabaseNotificationObserver`.
4. Now click **Approve** on **Booking #2** (`11:00–13:00`):
   - *Expected:* Red **`409 Conflict`** error banner (`"Cannot approve: another approved booking already occupies this time slot."`), leaving Booking #2 `PENDING`.
5. Enter reason `"Slot already allocated"` in Booking #2's reject box and click **Reject**:
   - *Expected:* Transitions `PendingState → RejectedState` and notifies Ali.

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
Show all tests green (`37 passed`) with isolated `tmp_path` test databases.
