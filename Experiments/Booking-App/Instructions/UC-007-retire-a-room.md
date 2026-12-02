# UC-007 Retire a room

## Goal
Let an administrator retire a room, so that the room is no longer offered for new reservations and its reservation history is kept. Only administrators may do this. Retiring changes the room's status only. Nothing is deleted. The refusal of new reservations and the kept history are provisional (FR-015, FR-016) and rest on unconfirmed charter assumptions.

## Read first
- Read `00-foundation.md` first. It fixes the stack, the folder layout, TBL-001 and TBL-002, the response conventions (JSON refusal body and status codes) and the shared rules.
- This file adds the retire endpoint to `app/rooms.py` (COMP-006). It uses `identity.py` (COMP-007) for the administrator check and does not change it.
- Other files this use case touches, built elsewhere:
  - UC-005 (Add a room) and UC-006 (Rename a room) share the administrator check and the admin pages.
  - UC-002 (Reserve a room) applies RUL-008 when a request names a retired room.
  - UC-001 (Browse rooms and availability) leaves retired rooms out of the room list and the free list.
- If a sibling file is not yet built, build only what is listed under What to build.

## What to build

### Screen
- HFS-004 Administrator room maintenance. The administrator selects a room in the list of existing rooms and chooses to retire it. The page sends the request to API-008 (IFC-005) and shows the answer: a confirmation that the room is retired, or the refusal reason. After a successful retirement the room is shown as retired and no longer offers a retire action. How the screen looks belongs to its own UI file. The page makes no decision itself (DEC-002, DEC-009).

### Endpoint
API-008 `POST /api/admin/rooms/{room_id}/retire`, owned by `app/rooms.py` (COMP-006).
- Input: `room_id` in the path. No body is needed.
- Steps, in this order:
  1. Ask `identity.py` who the requester is. If not identified, refuse with 401.
  2. Ask `identity.py` whether the requester holds the administrator role (IFC-007). If not, refuse with 403.
  3. Find the room in TBL-001. If it does not exist, refuse with 404.
  4. Set `status` to `retired` for that row (IFC-014). Change no other column and no other row.
- Output on success (200): a confirmation with the room's identifier, its name and the status `retired`.
  ```
  {"room_id": 3, "name": "Room 3.1", "status": "retired"}
  ```
- Errors use the foundation refusal body `{"refused": true, "reason": "..."}`:
  - 401 requester not identified;
  - 403 requester is not an administrator;
  - 404 room does not exist.
- The check order matters: a request that is not identified or not from an administrator must get 401 or 403 even when the room does not exist.

### Tables
- TBL-001 rooms: update `status` only, for the one room named. Written only by `rooms.py`.
- TBL-002 reservations: not written by this use case. Existing rows, active or cancelled, stay exactly as they are.

### Interfaces
- IFC-005 administrator pages to room catalogue (the call from HFS-004).
- IFC-007 room catalogue to identity and access (administrator role check).
- IFC-014 room catalogue to data store (the status change).

### Effects on other use cases
- API-001 and API-002 must stop listing the room as bookable or free once it is retired (RUL-013). Check that this holds. Change those endpoints only if they do not yet do it.
- API-003 must refuse a new reservation for the room (RUL-008, IFC-009). Check that it reads the status from `rooms.py`. Do not rebuild it here.

## Business rules that apply
- RUL-010 Adding, renaming and retiring a room are refused for any requester that `identity.py` does not confirm as holding the administrator role. The check is made on the server for every request, never only in the pages.
- RUL-009 Retiring or renaming a room deletes no rows from TBL-001 or TBL-002, and the room keeps its room_id. This rule is provisional.
- RUL-008 A new reservation request for a retired room is refused, using the room status read from `rooms.py` (IFC-009). This rule is provisional.
- RUL-013 The availability answer is worked out from the current rooms and reservations at the time of the request, with no stored copy or cache, and never lists a retired room as free.

## Done when
- An administrator who retires an existing bookable room on HFS-004 gets a confirmation that the room is retired.
- After that, the room no longer appears in the room list from API-001 or on HFS-001.
- After that, the room is never in the free list from API-002 for any date and slot, and a reservation request for it through API-003 is refused with a reason.
- The reservations the room had before retirement (active and cancelled) are still stored in TBL-002, unchanged. The room's row remains in TBL-001 with the same `room_id` and name.
- A person who is not identified gets a 401 refusal, and a person identified but not an administrator gets a 403 refusal. In both cases the room's status stays unchanged.
- The refusals for a non-administrator come from the server even when the request is sent without using the admin page.
- A request to retire a room id that does not exist, from an administrator, gets a 404 refusal.
- The retire action has no effect on any room other than the one named.
- The administrator pages are served from `app/static/admin/`, apart from the staff pages.

## Do not
- Do not delete any row, and do not add a table or a column.
- Do not touch TBL-002 rows, and do not cancel, move or hide future reservations of the retired room. Do not decide what happens to them; ask the person.
- Do not decide what retiring an already retired room does; ask the person. Until answered, do not add special handling beyond setting the status.
- Do not add an "un-retire" or reactivate action.
- Do not decide the sign-in method or how administrator status is given; ask the person. Call only the two functions in `identity.py`.
- Do not put the administrator check or any retirement decision in the pages. Hiding the retire control is not a security measure.
- Do not describe or style the screen here; that belongs in the HFS-004 file.
- Do not redefine TBL-001, TBL-002 or the shared rules; refer to them by ID.

## Traceability
Derives from: UC-007; PER-002; FR-014, FR-015, FR-016, FR-017; JS-011; API-008 (with API-001, API-002, API-003 checked for the effects above); TBL-001, TBL-002; RUL-008, RUL-009, RUL-010, RUL-013; IFC-005, IFC-007, IFC-009, IFC-014; HFS-004; DEC-002, DEC-007, DEC-008, DEC-009; COMP-002, COMP-006, COMP-007.
