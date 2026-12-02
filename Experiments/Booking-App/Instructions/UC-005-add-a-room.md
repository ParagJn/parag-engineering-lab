# UC-005 Add a room

## Goal
An administrator adds a room to the list of bookable rooms, and only administrators can do this (UC-005, PER-002, FR-012, FR-017). After the room is added, it appears in the room list that staff see (API-001) and can be reserved.

## Read first
- Read `00-foundation.md` first. It fixes the stack, the folder layout, the response conventions, TBL-001 and the shared rules. Do not describe them again here.
- This file depends on no other use case file. The identity module (`identity.py`, COMP-007) is described in the foundation. This file only calls its administrator check.
- The screen file for HFS-004 describes how the screen looks. This file describes only the behaviour.

## What to build

### Screen
- HFS-004 Administrator room maintenance. In the add-room part of this screen, the administrator types a room name and submits it. The page sends API-006 and shows the answer:
  - On success the page shows a confirmation that the room was added, and the new room appears in the list of existing rooms on the same screen.
  - On a refusal the page shows the reason returned by the server.
- The page makes no decision. It does not check the role and does not validate the name as a security measure (DEC-002, DEC-009). The page lives under `app/static/admin/`, apart from the staff pages.
- Hi-fi HFS-004 also shows a "Floor" field next to the name. The design stores no floor (TBL-001 has no floor column), so API-006 takes only the name. Do not decide how the floor field is handled; ask the person.

### Endpoint
- API-006 `POST /api/admin/rooms`. Owner: `rooms.py` (COMP-006). The room catalogue asks `identity.py` about the role (IFC-007) and writes through IFC-014.
  - Input (JSON): `{"name": "<room name>"}`. The requester is taken from `identity.py`, never from the body.
  - Order of checks: identify the requester, then the administrator role, then the name.
  - Success: status 201 with `{"room_id": <number>, "name": "<name>"}`.
  - Errors, each in the refusal shape from the foundation:
    - requester not identified: 401;
    - requester not an administrator: 403;
    - name missing, empty or only spaces: 400.

Example:
```
POST /api/admin/rooms
{"name": "Room 4.2"}

201
{"room_id": 5, "name": "Room 4.2"}
```

### Table
- TBL-001 rooms. Insert one row with the given name and `status` = `bookable`. `room_id` is assigned by the store. Only `rooms.py` writes this table. Change no other row and no other table.

### Interfaces
- IFC-007 room catalogue to identity and access: ask whether the requester is an administrator; refuse on no.
- IFC-014 room catalogue to data store: store the new room.
- IFC-005 administrator pages to room catalogue: the page sends the add request and gets a confirmation or a refusal. The call waits for the answer (DEC-010).

### Effect on other endpoints
- API-001 (`GET /api/rooms`, built by UC-001) lists the new room under its name once it is stored. Make no change to API-001 here.

## Business rules that apply
- RUL-010 Adding, renaming and retiring a room are refused for any requester that `identity.py` does not confirm as holding the administrator role. The check is made on the server for every request, never only in the pages. (Defined in the foundation; follow it exactly for API-006.)
- FR-012: the system lets an administrator add a room to the list of bookable rooms.
- FR-017: the administrator functions are unavailable to staff who are not administrators.
- RUL-009 (shared, in the foundation): adding a room deletes no row from TBL-001 or TBL-002.

## Done when
- An administrator who submits a name on HFS-004 gets a confirmation, and the new room appears in the list of existing rooms on that screen.
- After the room is added, a staff member who opens the room list sees the new room by its name.
- A new room can be reserved: a reservation request for it within office hours is not refused for being unknown or retired.
- A request to API-006 from a requester who is not identified is refused with 401.
- A request to API-006 from an identified requester who is not an administrator is refused with 403, and no row is added to TBL-001. This holds even when the request is sent without using the page.
- A request with a missing, empty or blank name is refused with 400 and no row is added.
- A new room has status `bookable`, and a second add request creates a second room with its own `room_id`; no existing room is changed.
- Each refusal carries `"refused": true` and a plain reason.

## Do not
- Do not decide the sign-in method or how administrator status is given; ask the person. Call only the administrator check in `identity.py`.
- Do not decide whether room names must be unique; ask the person. Add no uniqueness check.
- Do not decide whether a room holds a floor or capacity, or what HFS-004's floor field does; ask the person. Add no column to TBL-001.
- Do not add a maximum length for names beyond what the foundation says; ask the person.
- Do not accept a role or requester identifier from the request body or from the page.
- Do not build rename (UC-006), retire (UC-007), or the room list (UC-001) here.
- Do not describe or style the screen in this file.
- Do not add other tables, other endpoints, or any deletion of rows.

## Traceability
Derives from: UC-005, PER-002, JS-009, FR-012, FR-017, API-006, TBL-001, RUL-009, RUL-010, IFC-005, IFC-007, IFC-014, DEC-002, DEC-008, DEC-009, DEC-010, COMP-002, COMP-006, COMP-007, HFS-004.
