# UC-002 Reserve a room

## Goal
Let an office staff member (PER-001) reserve a free room for a date and time slot, and tell them at once either that the reservation was made (room, date, start and end times) or that it was refused, with the reason. The server must never store two active reservations for the same room and an overlapping slot, and must accept only slots wholly within 08:00 to 18:00 on weekdays. Derives from FR-003 to FR-008 and FR-018.

## Read first
- Read `00-foundation.md` first. It fixes the stack, the folder layout, TBL-001, TBL-002, the response conventions (JSON, status codes, the refusal body) and the shared rules. Do not repeat them here.
- The screens HFS-001 and HFS-002 have their own UI files. Follow those files for how the screens look. This file covers only behaviour.
- UC-001 (availability, API-002) and UC-007 (retire a room) are separate files. This use case only reads the room status through IFC-009.

## What to build
Build in `app/reservations.py` (COMP-003) and `app/hours.py` (COMP-004). Pages are static files in `app/static/staff/`.

**Screens**
- HFS-001 Browse and reserve rooms. The person chooses a date, a start time and an end time, picks a room that is free for that slot, and chooses to reserve it. The page sends API-003 and waits for the answer. The page makes no booking, hours or identity decision (DEC-002).
- HFS-002 Reservation confirmation and refusal notices. After the call, the person is shown the confirmation (room, date, start time, end time) or the refusal reason returned by the server. The page shows the server's wording and does not make up its own reasons.

**API-003 POST /api/reservations** (owner: COMP-003, IFC-001)
- Input (JSON): `room_id`, `date` (`YYYY-MM-DD`), `start_time` (`HH:MM`), `end_time` (`HH:MM`). The requester is never sent by the page. It is taken from `identity.py` (IFC-010).
- Success: 201 with `reservation_id`, room, date, start time and end time (RUL-014). The room is given as its `room_id` and its current name.
- Errors, each as the refusal body from the foundation:
  - 400: a field is missing or malformed, or `end_time` is not later than `start_time`;
  - 401: the requester is not identified;
  - 404: the room does not exist;
  - 422: the room is retired (RUL-008);
  - 422: the slot is not wholly within 08:00 to 18:00 (RUL-004);
  - 422: the date is a Saturday or Sunday (RUL-005);
  - 409: the room already has an overlapping active reservation, including when a simultaneous request won (RUL-001, RUL-002).

**Order of work inside API-003**
1. Validate the input shape (400).
2. Ask `identity.py` who the requester is (401).
3. Ask `rooms.py` for the room status through IFC-009 (404, then 422 if retired).
4. Ask `hours.py` for accept or refuse through IFC-008 (422). No row is written before it answers accept (RUL-007).
5. Write the row through IFC-011 as one all-or-nothing write that the store itself checks for overlap, as described under TBL-002 in the foundation. If the store rejects it, answer 409.

**Office-hours module (COMP-004)**
- `hours.py` takes a date and a start and end time and returns accept or refuse with a reason. It reads open time, close time and weekend days from `settings.py` (DEC-005).
- It does not check double-booking or room status.

**Tables touched**
- TBL-002: insert one `active` row with the `requester_id` from `identity.py` (RUL-011).
- TBL-001: read only, through `rooms.py`.

**Interfaces used:** IFC-001, IFC-008, IFC-009, IFC-010, IFC-011.

Example request and success answer:
```
POST /api/reservations
{"room_id": 1, "date": "2026-10-12", "start_time": "08:00", "end_time": "09:00"}

201 {"reservation_id": 7, "room_id": 1, "room_name": "Room 2.1",
     "date": "2026-10-12", "start_time": "08:00", "end_time": "09:00"}
```

## Business rules that apply
- RUL-001 A reservation request is refused when its room already has an active reservation that overlaps the requested date and time slot.
- RUL-002 When two or more requests for the same room and an overlapping slot arrive at the same time, at most one is stored and all others are refused.
- RUL-003 A refused reservation request leaves no new, partial or pending row in TBL-002 and leaves existing reservations unchanged (shared; see the foundation).
- RUL-004 A reservation request is refused when any part of its slot falls outside 08:00 to 18:00.
- RUL-005 A reservation request for a slot on a Saturday or Sunday is refused.
- RUL-006 A reservation that meets all other rules and starts at 08:00 or ends at 18:00 on a weekday is accepted.
- RUL-007 No reservation is written until COMP-004 has answered accept for the requested slot.
- RUL-008 A new reservation request for a retired room is refused (shared; provisional).
- RUL-011 Every stored reservation carries the requester_id given by `identity.py`, never a value supplied by the page (shared).
- RUL-012 After a reservation is cancelled, a new reservation for the same room and slot is accepted (shared). Only `active` rows count for overlaps.
- RUL-014 Every accepted reservation is answered with a confirmation stating the room, the date, the start time and the end time.
- RUL-015 Every refused reservation request is answered with a statement that it was refused and the reason.
- RUL-018 Every reservation request is answered at once, with a confirmation or a refusal. None is queued or left pending.

## Done when
- A signed-in staff member who uses HFS-001 to reserve a free room for a weekday slot within office hours gets a confirmation on HFS-002 stating the room, date, start time and end time.
- A request for 08:00 to 09:00 on a weekday is accepted, and so is a request for 17:00 to 18:00 (RUL-006).
- A request that starts before 08:00, or ends after 18:00, is refused with status 422 and a reason that mentions office hours (RUL-004).
- A request on a Saturday or a Sunday is refused with status 422 and a reason that mentions weekdays (RUL-005).
- A second request for the same room and exactly the same slot is refused with status 409 and a reason that says the room is already booked.
- A request whose slot partly overlaps an active reservation for the same room and date is refused with status 409. A request for the same room that starts exactly when the other ends is accepted.
- A request for the same slot in a different room is accepted.
- When several requests for the same room and slot are sent at the same time, exactly one is accepted and all the others are refused. After the test, only one active row exists for that slot (RUL-002).
- After any refusal, the set of reservations is identical to the set before the request (RUL-003).
- A request for a retired room is refused with status 422 and a reason that says the room is retired. A request for a room that does not exist gets 404.
- A request with a missing or malformed field, or an end time not later than the start time, gets 400.
- A request from a requester that `identity.py` does not identify gets 401 and stores nothing.
- A `requester_id` sent in the request body is ignored. The stored row carries the identifier from `identity.py` (RUL-011).
- After the reservation is cancelled through API-004, the same room and slot can be reserved again (RUL-012).
- Every request is answered with a confirmation or a refusal in the same call. No reservation is left pending (RUL-018).

## Do not
- Do not describe or style screens here. HFS-001 and HFS-002 are covered by their own UI files.
- Do not put any booking, office-hours or identity decision in the pages (DEC-002). The page must not pre-check the rules in place of the server.
- Do not check overlap only in application memory or with a check before the write that is not part of the same transaction (DEC-003).
- Do not write to TBL-001, and do not add tables or columns.
- Do not take the requester from the request body.
- Do not decide the sign-in method; ask the person. Use the two functions of `identity.py` only.
- Do not decide the slot length, the four-hour maximum, public holidays, the time zone, whether past slots may be reserved, or how far ahead a room may be reserved; ask the person. Read hours and weekend days from `settings.py`.
- Do not decide what happens to future reservations when a room is retired.
- Do not add recurring bookings, changing a reservation, queued requests, or e-mail or calendar notices.
- Do not build cancellation (UC-003), the list of own reservations (UC-004) or availability (UC-001) in this file.

## Traceability
Derives from: UC-002; PER-001; FR-003, FR-004, FR-005, FR-006, FR-007, FR-008, FR-011, FR-015, FR-018; JS-003, JS-004, JS-005, JS-006; API-003; TBL-001, TBL-002; RUL-001, RUL-002, RUL-003, RUL-004, RUL-005, RUL-006, RUL-007, RUL-008, RUL-011, RUL-012, RUL-014, RUL-015, RUL-018; HFS-001, HFS-002; IFC-001, IFC-008, IFC-009, IFC-010, IFC-011; DEC-002, DEC-003, DEC-005, DEC-010; COMP-001, COMP-003, COMP-004.
