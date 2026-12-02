# UC-001 Browse rooms and availability

## Goal
Let an office staff member (PER-001) see the list of bookable rooms and, for a chosen date and time slot, see which rooms are free and which are reserved. Retired rooms are never offered as free. This file builds the read side only: API-001 (room list) and API-002 (availability), plus the behaviour of the staff page HFS-001 for these two actions. It changes no data.

## Read first
- Read `00-foundation.md` first. It fixes the stack (Python, FastAPI, SQLite), the folder layout, TBL-001 and TBL-002, the response conventions (JSON, refusal body, status codes) and the shared rules RUL-012, RUL-013 and RUL-017.
- The page for this use case is HFS-001. Its look and its states are described in its own UI file and in the UI guide, not here.
- Reserving a room from the same page belongs to UC-002. Do not build it here.
- Retiring and renaming rooms belong to UC-007 and UC-006. This file only has to show their effect correctly.

## What to build

### API-001 GET /api/rooms (owner: `app/rooms.py`, COMP-006; IFC-003)
- Method and path: GET `/api/rooms`.
- Input: none.
- Output (200): a list of rooms, each with `room_id` and the current `name`. Only rooms whose status is `bookable` are listed. Retired rooms are left out.
- Errors: only a failure of the store; return a refusal body in the foundation format with status 500 and a plain reason.
- Reads TBL-001 only.

Example response:
```
{"rooms": [{"room_id": 1, "name": "Room 2.1"}, {"room_id": 2, "name": "Room 3.1"}]}
```

### API-002 GET /api/availability (owner: `app/availability.py`, COMP-005; IFC-002, IFC-012, IFC-013)
- Method and path: GET `/api/availability`.
- Inputs (query parameters): `date` (`YYYY-MM-DD`), `start` (`HH:MM`), `end` (`HH:MM`).
- Output (200): two lists for that slot.
  - `free`: bookable rooms with no `active` reservation overlapping the slot.
  - `reserved`: bookable rooms with at least one `active` reservation overlapping the slot.
  - Each entry carries `room_id` and the current `name`.
  - Overlap means `existing.start_time < end` and `start < existing.end_time` for the same room and date, as in the foundation.
- Retired rooms appear in neither list; in particular they are never in `free`.
- Errors, in the foundation refusal format: 400 when `date`, `start` or `end` is missing or malformed, or when `end` is not later than `start`.
- Read rooms through `rooms.py` (IFC-012) and reservations from TBL-002 (IFC-013). Work the answer out on every request. Keep no stored copy and no cache.
- Do not apply the office-hours rule here. A slot outside office hours may be looked up; the refusal for such a slot belongs to UC-002.
- Do not require the requester to be identified; whether availability may be viewed without signing in is not settled (see Do not).

Example response:
```
{"free": [{"room_id": 1, "name": "Room 2.1"}],
 "reserved": [{"room_id": 2, "name": "Room 3.1"}]}
```

### Screen HFS-001 Browse and reserve rooms (behaviour only)
- When the person opens the page, it calls API-001 and shows the rooms returned.
- The person chooses a date, a start time and an end time and asks to check availability. The page calls API-002 with those values and shows each room as free or reserved for that slot.
- If the system answers with a refusal (for example 400), the page shows the reason sent by the server and keeps the previous room list.
- The page makes no decision of its own about rooms or slots (DEC-002). It only collects input and shows the answer.
- The reserve action on this page is built in UC-002.

### Tables touched
- TBL-001 rooms: read only.
- TBL-002 reservations: read only.

## Business rules that apply
- RUL-013 The availability answer is worked out from the current rooms and reservations at the time of the request, with no stored copy or cache, and never lists a retired room as free.
- RUL-012 After a reservation is cancelled, the slot is shown as free and a new reservation for the same room and slot is accepted. Here: a cancelled reservation (status `cancelled`) must not make a room show as reserved.
- RUL-017 After a rename, the new name is shown wherever the room is listed, including the room list and the availability answer.
- Retired rooms are not listed by API-001 and never appear as free in API-002 (FR-001, FR-020; status values from TBL-001).

## Done when
- Calling GET `/api/rooms` returns every room whose status is `bookable`, each with its identifier and current name.
- A room that has been retired does not appear in the answer of GET `/api/rooms`.
- Calling GET `/api/availability` with a valid date, start and end returns a `free` list and a `reserved` list.
- A bookable room with an active reservation overlapping the slot is in `reserved` and not in `free`.
- A bookable room with no overlapping active reservation is in `free`.
- A reservation that ends exactly when the requested slot starts, or starts exactly when it ends, does not make the room reserved.
- A retired room appears in neither list of the availability answer, even when it has no reservation for the slot.
- After a reservation is cancelled, the next availability request for the same slot lists that room as free.
- After a room is renamed, both GET `/api/rooms` and GET `/api/availability` show the new name.
- A request to GET `/api/availability` with a missing or malformed date or time, or with an end time not later than the start time, is answered with status 400 and a refusal with a reason.
- On HFS-001, opening the page shows the bookable rooms, and checking a date and time slot shows each room as free or reserved for it.
- On HFS-001, when the server refuses the availability request, the person sees the server's reason.
- No reservation or room row is created, changed or deleted by any call in this use case.

## Do not
- Do not describe or build how HFS-001 looks; that belongs in its UI file.
- Do not build reserving, cancelling or listing own reservations; those are UC-002, UC-003 and UC-004.
- Do not add a cache or a stored availability table (RUL-013, DEC-006).
- Do not apply office-hours or weekend rules in the availability answer.
- Do not decide whether availability may be viewed by someone who is not signed in; ask the person. Add no identity check to API-001 or API-002 until it is answered.
- Do not decide the slot length or a limit on how far ahead or into the past a date may be; ask the person. Accept any valid date and any start before end.
- Do not return floor, capacity or other room details; only `room_id` and `name`.
- Do not add a response-time target; none is given.
- Do not change the tables or the shared rules in `00-foundation.md`.

## Traceability
Derives from: UC-001; PER-001, PER-002; FR-001, FR-002, FR-020; JS-001, JS-002; API-001, API-002; TBL-001, TBL-002; RUL-012, RUL-013, RUL-017; IFC-002, IFC-003, IFC-012, IFC-013; DEC-002, DEC-006, DEC-007; COMP-001, COMP-005, COMP-006; HFS-001.
