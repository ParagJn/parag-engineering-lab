# UC-004 View own reservations

## Goal
Let an office staff member (PER-001) see the reservations they have made, so that they can choose which one to cancel. This use case builds the read-only list behind the "my reservations" view. It derives from FR-011 and FR-019.

## Read first
- Read `00-foundation.md` first. It fixes the stack, the folder layout, TBL-001, TBL-002, the response conventions (JSON, status codes, the refusal body) and the shared rules.
- UC-003 (Cancel a reservation) uses the list built here to pick a reservation. This file does not build cancellation. Read the UC-003 file if you build both.
- UC-002 (Reserve a room) creates the rows this list shows. It does not need to exist for this file to be built, but the list stays empty until reservations exist.
- The UI file for HFS-003 describes how the screen looks. This file describes only the behaviour.

## What to build

### Endpoint
API-005 `GET /api/reservations/mine`, in `app/reservations.py` (COMP-003, called through IFC-001).
- Input: none. The requester is taken from `identity.py` through IFC-010. The page sends no requester identifier and the endpoint accepts none.
- Output (200): a JSON list of the requester's reservations. Each item has `reservation_id`, `room_id`, `room_name`, `reservation_date`, `start_time`, `end_time`. The room name is the room's current name read from TBL-001, so a renamed room shows its new name (RUL-017).
- Error cases, in the refusal body from the foundation:
  - 401 when `identity.py` does not identify the requester.
  - 503 or the framework's default error when the store is unavailable. Add no other error case.
- An empty list is a normal 200 answer, not an error.
- Order the list by `reservation_date`, then `start_time`, so the output is the same on every call.

### Tables touched (TBL-002, TBL-001)
- Read TBL-002 for rows whose `requester_id` equals the requester given by `identity.py`.
- Read TBL-001 only to get each room's current name. A retired room's reservations are still listed, because history is kept (RUL-009).
- Write nothing. This use case changes neither table.

### Interface
- IFC-010: `reservations.py` asks `identity.py` who the requester is. If the answer is "not identified", return 401 and read nothing.
- IFC-011: `reservations.py` reads reservations from the store.

### Screen
- HFS-003 My reservations and cancellation. The person opens "My Reservations" from the staff pages in `app/static/staff/`. The page calls API-005 and shows each reservation with its room, date, start time and end time, and a way to start a cancellation (the cancellation itself is UC-003). When the list is empty the page says that the person has no reservations. If the call is refused with 401, the page shows the refusal reason. The page makes no decision about which reservations belong to the person.

## Business rules that apply
- RUL-016 The "my reservations" answer contains only reservations made by the requester. This rule belongs to this use case, so build it here. Filter on the server by the `requester_id` given by `identity.py`, never by a value from the page.
- RUL-011 (shared, see the foundation) Every stored reservation carries the `requester_id` given by `identity.py`. The list relies on this value to find the person's rows.
- RUL-012 (shared, see the foundation) A cancelled slot is shown as free again. For this list: a reservation that has been cancelled must not be shown as one the person can still cancel (see Do not about what the list includes).
- RUL-017 (shared, see the foundation) After a rename, the new name is shown wherever the room is listed, so this list shows the room's current name.

## Done when
- A signed-in staff member who has made two reservations calls the "my reservations" view and sees exactly those two, each with room name, date, start time and end time.
- A second staff member who has made no reservations sees an empty list and a message saying there are none, not an error.
- Reservations made by another person never appear in the list, even when they are for the same room and date (RUL-016).
- Sending a different person's identifier in the URL, query or body of the request does not change whose reservations are returned (RUL-011, RUL-016).
- A request from a requester that `identity.py` does not identify gets a 401 refusal with a plain-sentence reason, and no reservation data.
- After the administrator renames a room, the list shows the new name for reservations in that room (RUL-017).
- After the administrator retires a room, the person's earlier reservations in it are still listed (RUL-009).
- After a reservation is cancelled through UC-003, it is no longer offered in the list as one to cancel.
- Calling the endpoint never changes the number or content of rows in TBL-001 or TBL-002.
- The list for one person is in date and start-time order.

## Do not
- Do not decide how users sign in or how the requester is identified; ask the person. Call only the two functions in `identity.py` described in the foundation.
- Do not decide whether the list includes past reservations; ask the person. Until it is settled, the only fixed point is that cancelled rows are not offered for cancellation. Do not add a date filter, a status filter option or paging.
- Do not decide who may cancel a reservation; ask the person. This use case only lists; add no ownership check for cancellation here.
- Do not accept a requester identifier from the page, and do not add a parameter for it.
- Do not add other endpoints, other tables or other columns.
- Do not describe or style the screen here; the HFS-003 file does that.
- Do not build cancellation, reservation or room maintenance in this file.
- Do not put any filtering decision in the page. The server filters.

## Traceability
Derives from: UC-004, PER-001, FR-011, FR-019, JS-007; API-005; TBL-001, TBL-002; RUL-011, RUL-012, RUL-016, RUL-017, RUL-009; IFC-001, IFC-010, IFC-011; COMP-001, COMP-003, COMP-007; HFS-003; DEC-002, DEC-008.
