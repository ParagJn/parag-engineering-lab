# Foundation: Meeting Room Booking

## Goal
Build the shared base of the Meeting Room Booking web application. Office staff on floors two to four browse rooms, reserve a room for a slot and cancel. An administrator adds, renames and retires rooms. The application must never hold two active reservations for the same room and an overlapping slot, and must accept bookings only within 08:00 to 18:00 on weekdays.

This file settles the stack, the folder layout, the two tables, the rules several use cases need, and the shared response conventions. Each use case file builds on it:
- UC-001 Browse rooms and availability
- UC-002 Reserve a room
- UC-003 Cancel a reservation
- UC-004 View own reservations
- UC-005 Add a room
- UC-006 Rename a room
- UC-007 Retire a room

Reporting, calendar integration and mobile apps are out of scope. Nothing in this file serves them.

## Stack and layout
The design leaves the technology open (DEC-001, DEC-004). The foundation therefore fixes it as follows, so every file uses the same one:
- Language: Python 3.11 or later.
- Framework: FastAPI, served by uvicorn, as one web application split into modules (DEC-001).
- Database: SQLite through the standard `sqlite3` module. It is a transactional store that can enforce all-or-nothing writes (DEC-004).
- Pages: plain HTML, CSS and JavaScript files served from `app/static/`. The pages only collect input and show answers. Every decision is made on the server (DEC-002).
- Every call waits for its answer. No request is queued (DEC-010).

Folder layout (one module per component of the design):
```
requirements.txt        fastapi, uvicorn
app/main.py             creates the app, mounts routers and static pages
app/settings.py         office open/close times, weekend days, database path
app/db.py               connection helper, creates tables from schema.sql
app/schema.sql          TBL-001 and TBL-002
app/identity.py         COMP-007: who is the requester, are they an administrator
app/hours.py            COMP-004: office-hours check (IFC-008)
app/rooms.py            COMP-006: room catalogue, owns API-001, API-006..008
app/reservations.py     COMP-003: owns API-003, API-004, API-005
app/availability.py     COMP-005: owns API-002
app/static/staff/       COMP-001 pages
app/static/admin/       COMP-002 pages, kept apart from the staff pages (DEC-009)
tests/                  the acceptance tests (99-acceptance.md)
```

Identity module (COMP-007): `identity.py` is the only place that decides who the requester is and whether they hold the administrator role (DEC-008). It exposes two functions: one returns the requester identifier or "not identified", the other answers yes or no for the administrator role. Other modules call these two functions and never read credentials themselves.

Response conventions, used by every endpoint:
- Bodies are JSON. Dates are `YYYY-MM-DD` and times are `HH:MM`.
- Success returns 200, or 201 when a row is created.
- A refusal returns `{"refused": true, "reason": "<plain sentence>"}` with these status codes:
  - 400 missing or malformed input;
  - 401 requester not identified;
  - 403 requester is not an administrator;
  - 404 room or reservation does not exist;
  - 409 the slot is already booked;
  - 422 any other business refusal (outside hours, weekend, retired room).

## Tables
Create both tables in `app/schema.sql`, and create them on start-up if they are missing.

TBL-001 rooms (written only by `rooms.py`):
| Column | Type | Constraint |
|---|---|---|
| room_id | integer | primary key, auto-assigned |
| name | text | not null, not empty |
| status | text | not null, one of `bookable` or `retired`, default `bookable` |

A room is never deleted. A rename changes only `name`. A retirement changes only `status`.

TBL-002 reservations (written only by `reservations.py`):
| Column | Type | Constraint |
|---|---|---|
| reservation_id | integer | primary key, auto-assigned |
| room_id | integer | not null, refers to TBL-001 |
| requester_id | text | not null, the identifier given by `identity.py` |
| reservation_date | text | not null, `YYYY-MM-DD` |
| start_time | text | not null, `HH:MM` |
| end_time | text | not null, `HH:MM`, later than `start_time` |
| status | text | not null, one of `active` or `cancelled`, default `active` |

Overlap protection (DEC-003): the store itself must reject, as one all-or-nothing write, a new row whose room and date match an `active` row with `existing.start_time < new.end_time` and `new.start_time < existing.end_time`. Do the check and the insert inside one write transaction (for example `BEGIN IMMEDIATE`), or use a database trigger. A check in application memory is not enough, because it fails when requests arrive together. A rejected write leaves no row. `reservations.py` turns the rejection into the 409 refusal.

A cancelled row is kept as history. Only `active` rows count for overlaps.

## Shared rules
These rules are needed by more than one use case. Every file that touches them must follow them exactly.

- RUL-003 A refused reservation request leaves no new, partial or pending row in TBL-002 and leaves existing reservations unchanged. (UC-002; also proves the overlap protection above.)
- RUL-008 A new reservation request for a retired room is refused, using the room status read from `rooms.py` (IFC-009). This rule is provisional. (UC-002, UC-007.)
- RUL-009 Retiring or renaming a room deletes no rows from TBL-001 or TBL-002, and the room keeps its room_id. This rule is provisional. (UC-006, UC-007.)
- RUL-010 Adding, renaming and retiring a room are refused for any requester that `identity.py` does not confirm as holding the administrator role. The check is made on the server for every request, never only in the pages. (UC-005, UC-006, UC-007.)
- RUL-011 Every stored reservation carries the requester_id given by `identity.py`, never a value supplied by the page. (UC-002, UC-004.)
- RUL-012 After a reservation is cancelled, the slot is shown as free and a new reservation for the same room and slot is accepted. (UC-001, UC-002, UC-003.)
- RUL-013 The availability answer is worked out from the current rooms and reservations at the time of the request, with no stored copy or cache, and never lists a retired room as free. (UC-001, UC-007.)
- RUL-017 After a rename, the new name is shown wherever the room is listed, including the room list and the availability answer. (UC-001, UC-006.)

The following rules belong to one use case each. The use case file for that use case states and builds them: RUL-001, RUL-002, RUL-004, RUL-005, RUL-006, RUL-007, RUL-014, RUL-015 and RUL-018 for UC-002, and RUL-016 for UC-004.

## How to run it
```
python -m venv .venv
. .venv/bin/activate            # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
- The database file path is read from the environment variable `MRB_DB_PATH` (default `data/mrb.sqlite3`). The tables are created on first start.
- The application is then at `http://127.0.0.1:8000`. The acceptance tests read this address from `APP_BASE_URL`.
- Run the tests with `pytest tests/` while the application is running.

## Do not
- Do not decide the sign-in method or how administrator status is given; ask the person. Write `identity.py` only once the person has answered, and keep every mechanism inside that one file. Add no sign-in endpoint, no users table and no role table until then.
- Do not decide who may cancel a reservation (owner only, or also an administrator); ask the person. API-004 has no ownership check until it is settled.
- Do not decide the slot length, whether the four-hour maximum is enforced, whether public holidays are office days, or which time zone applies; ask the person. Take the office hours, weekend days and any holiday list from `settings.py`, never as fixed values spread through the code (DEC-005).
- Do not decide whether a past slot may be reserved, how far ahead a room may be reserved, whether room names must be unique, or whether a room holds a floor or capacity. Store only the columns listed above.
- Do not decide what happens to future reservations when a room is retired. New reservations only are refused (RUL-008).
- Do not delete rows from TBL-001 or TBL-002, and do not add other tables.
- Do not put any booking, office-hours or administrator decision in the pages. Hiding a control is not a security measure.
- Do not add reporting, calendar integration, mobile apps, recurring bookings, or moving a reservation to another time.
- Do not put secrets or credentials in any file.

## Traceability
Derives from: UC-001, UC-002, UC-003, UC-004, UC-005, UC-006, UC-007; API-001, API-002, API-003, API-004, API-005, API-006, API-007, API-008; TBL-001, TBL-002; RUL-003, RUL-008, RUL-009, RUL-010, RUL-011, RUL-012, RUL-013, RUL-017 (shared here), and RUL-001, RUL-002, RUL-004, RUL-005, RUL-006, RUL-007, RUL-014, RUL-015, RUL-016, RUL-018 (assigned to one use case each); DEC-001, DEC-002, DEC-003, DEC-004, DEC-005, DEC-006, DEC-007, DEC-008, DEC-009, DEC-010; IFC-008, IFC-009, IFC-011; COMP-001 to COMP-008.
