# UC-006 Rename a room

## Goal
Let an administrator rename an existing room, so that the new name is shown wherever the room is listed. Only administrators may do this. The room keeps its identifier and all of its reservations. This delivers UC-006 (journey step JS-010) for persona PER-002.

## Read first
- Read `00-foundation.md` first. It fixes the stack, the folder layout, TBL-001, the response conventions (JSON body, refusal shape and status codes) and the shared rules this file refers to.
- This file depends on no other use case file. Rooms must exist before one can be renamed, and they are created by UC-005 (add a room). For testing, a room may also be inserted directly into TBL-001.
- The screen for this use case is HFS-004, which has its own UI file. Read that file for how the screen looks. This file describes only behaviour.

## What to build

### Endpoint
API-007 `PATCH /api/admin/rooms/{room_id}`, owned by `app/rooms.py` (COMP-006).

- Input: the room identifier in the path. The new name is in the JSON body, for example:
```
PATCH /api/admin/rooms/3
{"name": "Room 2.1 West"}
```
- Output on success (200): the room identifier and the new name, for example `{"room_id": 3, "name": "Room 2.1 West"}`.
- Order of checks:
  1. Ask `identity.py` who the requester is. If not identified, refuse with 401.
  2. Ask `identity.py` whether the requester holds the administrator role (IFC-007). If not, refuse with 403.
  3. Check that the room exists. If not, refuse with 404.
  4. Check that the name is present and not empty after trimming spaces. If not, refuse with 400.
  5. Update only the `name` column of the row in TBL-001 (IFC-014) and return the confirmation.
- Every refusal uses the shared refusal shape from the foundation, with a plain-sentence reason. A refused request changes nothing in TBL-001.

### Table touched
- TBL-001 rooms: update only `name`. Do not change `room_id` or `status`. Do not touch TBL-002.

### Screen
- HFS-004 Administrator room maintenance, in `app/static/admin/` (COMP-002, kept apart from the staff pages, DEC-009).
  - The administrator chooses an existing room in the list, types a new name and submits the change.
  - The page sends API-007 and waits for the answer (DEC-010).
  - On success the page shows the confirmation and the room's new name in the list of existing rooms.
  - On a refusal the page shows the reason it was given and leaves the old name in place.
  - The page decides nothing. Whether the person is an administrator is decided only by the server.

### Where the new name must appear
- The new name must be what API-001 (`GET /api/rooms`) returns for that room from the next request on, as long as the room is bookable.
- It must also be what API-002 (`GET /api/availability`) returns for that room, whether free or reserved.
- The new name must appear in the lists on the staff pages (HFS-001), the administrator list on HFS-004 and "my reservations" (HFS-003) wherever those pages show a room name. Those pages read the name from the endpoints and do not keep their own copy.
- Do not add a stored copy of the room name anywhere else, including in TBL-002.

### Interfaces
- IFC-005: administrator pages (COMP-002) to room catalogue (COMP-006). The call waits for the answer.
- IFC-007: room catalogue to identity and access. It returns yes or no for the administrator role.
- IFC-014: room catalogue to data store.

## Business rules that apply
- RUL-010 Adding, renaming and retiring a room are refused for any requester that `identity.py` does not confirm as holding the administrator role. The check is made on the server for every request, never only in the pages.
- RUL-009 Retiring or renaming a room deletes no rows from TBL-001 or TBL-002, and the room keeps its room_id. This rule is provisional.
- RUL-017 After a rename, the new name is shown wherever the room is listed, including the room list and the availability answer.

## Done when
- An administrator who renames room 3 to "Room 2.1 West" gets a 200 answer with `room_id` 3 and the name "Room 2.1 West".
- After that, `GET /api/rooms` lists room 3 under the new name and no longer under the old name, and the list has no extra or missing room.
- After that, `GET /api/availability` for any valid slot shows room 3 under the new name, in the free list or the reserved list.
- After a rename, `GET /api/reservations/mine` for the person who reserved that room shows the new room name, and the old reservations are still there.
- After a rename, the room keeps the same `room_id`, its `status` is unchanged, and the number of rows in TBL-001 and TBL-002 is unchanged.
- A rename request from someone who is not identified is refused with 401 and the name does not change.
- A rename request from an identified person who is not an administrator is refused with 403 and the name does not change.
- A rename request for a room that does not exist is refused with 404.
- A rename request with a missing, empty or blank name is refused with 400 and the old name stays.
- Sending the rename request directly, without using the administrator page, gives the same refusals.
- On HFS-004 the administrator can pick a room, enter a new name, submit, and then see the confirmation and the new name in the list.
- On HFS-004 a refused rename shows the refusal reason and the old name stays.

## Do not
- Do not describe or build how HFS-004 looks in this work; the screen has its own UI file.
- Do not describe or re-create TBL-001 or the shared rules; use them as the foundation states them.
- Do not decide the sign-in method or how administrator status is given; ask the person. Call only the two functions in `identity.py`.
- Do not decide whether room names must be unique; ask the person. Do not add a uniqueness check.
- Do not decide a maximum length or allowed characters for a name; ask the person. Refuse only a missing or blank name.
- Do not decide what happens when a room is renamed to its current name; accept it as an ordinary rename.
- Do not decide whether a retired room may be renamed; ask the person. Do not add a status check to API-007 beyond what is listed above.
- Do not add a floor, capacity or any other room column.
- Do not change `status`, delete any row, or write to TBL-002.
- Do not make the administrator check in the pages only; hiding a control is not a security measure.
- Do not add a sign-in endpoint, a users table or a role table.
- Do not add, retire or list-all-rooms endpoints in this work; those belong to other use cases.

## Traceability
Derives from: UC-006; PER-002; JS-010; FR-013, FR-016, FR-017; API-007; API-001, API-002 (they must show the new name); TBL-001; RUL-009, RUL-010, RUL-017; IFC-005, IFC-007, IFC-014; DEC-002, DEC-007, DEC-008, DEC-009, DEC-010; COMP-002, COMP-006, COMP-007; HFS-004.
