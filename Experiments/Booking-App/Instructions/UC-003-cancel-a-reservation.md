# UC-003 Cancel a reservation

## Goal
Let an office staff member (PER-001) cancel a reservation they no longer need. After the cancellation the room is free for that slot and a new reservation for the same room and slot is accepted (FR-009, FR-010). The staff member sees the confirmation and the reservation is no longer offered for cancelling.

## Read first
- Read `00-foundation.md` first. It settles the stack, the folder layout, TBL-002, the response conventions (refusal body and status codes) and the shared rules RUL-011, RUL-012 and RUL-013.
- This use case needs a reservation to exist and the requester to be identified. The reservations are made by UC-002, and the list a person chooses from is built by UC-004 (API-005). Read those files if they are available. The cancel action can be built and tested on its own with rows in TBL-002.
- The screen the person uses is described in its own UI file. Do not describe it here.

## What to build

### Screen (HFS-003, behaviour only)
- HFS-003 My reservations and cancellation. The person chooses one of their reservations and asks to cancel it. The page sends API-004 and shows the answer: the confirmation that the reservation is cancelled, or the refusal reason from the server. After a success the cancelled reservation no longer appears in the person's list. The page makes no decision about whether the cancellation is allowed (DEC-002).

### Endpoint
- API-004 `DELETE /api/reservations/{reservation_id}`. Owner: `app/reservations.py` (COMP-003).
  - Input: `reservation_id` in the path. The requester is taken from `identity.py` (IFC-010) and is never sent by the page.
  - Success: 200 with a JSON confirmation that the reservation is cancelled, stating its identifier, e.g. `{"cancelled": true, "reservation_id": 12}`.
  - Errors, using the foundation's refusal body `{"refused": true, "reason": "..."}`:
    - 401, the requester is not identified.
    - 404, the reservation does not exist.
    - 404, the reservation is already cancelled. The reason must say it is already cancelled or does not exist.
  - Effect: set `status` to `cancelled` on that TBL-002 row, in one all-or-nothing write (IFC-011). Delete nothing. Change no other column and no other row.
  - A path value that is not a whole number is refused with 400.

### Tables
- TBL-002 reservations: read the row, and change only its `status` from `active` to `cancelled`. Only `reservations.py` writes it. TBL-001 is not touched.

### Interfaces
- IFC-010 `reservations.py` asks `identity.py` who the requester is.
- IFC-011 `reservations.py` writes the cancellation to the data store and gets back the result.
- IFC-001 the staff page calls `reservations.py` and waits for the answer (DEC-010).

### Effect on other answers
- Once cancelled, the row does not count for overlaps (see the overlap protection in the foundation), so API-003 accepts a new reservation for the same room and slot, and API-002 lists the room as free for it (RUL-012, RUL-013).

## Business rules that apply
- RUL-012 After a reservation is cancelled, the slot is shown as free and a new reservation for the same room and slot is accepted. Prove it in both directions: the room is free in API-002 and a new API-003 request for the same room and slot succeeds.
- RUL-013 (shared, in the foundation) The availability answer is worked out from the current data at the time of the request, so it shows the slot as free straight after the cancellation. Add no cache.
- RUL-011 (shared, in the foundation) Reservations carry the requester_id given by `identity.py`. This use case never reads or changes that value.
- RUL-003 (shared, in the foundation) A refused request changes nothing. A refused cancellation (401, 404) leaves every row in TBL-002 unchanged.

## Done when
- Cancelling an active reservation of mine returns 200 with a confirmation, and the page shows that the reservation is cancelled.
- After that, my reservation list (API-005, UC-004) no longer shows it.
- After that, asking for availability (API-002) for the same date and slot shows the room as free.
- After that, reserving the same room and slot (API-003) is accepted.
- Cancelling the same reservation a second time returns 404 with a refusal reason, and changes nothing.
- Cancelling a reservation identifier that does not exist returns 404 with a refusal reason.
- A request from someone who is not identified returns 401 with a refusal reason, and the reservation stays active.
- A path value that is not a number returns 400.
- After a cancellation the row is still in TBL-002 with status `cancelled`, and no row is deleted.
- Cancelling one reservation changes no other reservation.

## Do not
- Do not decide who may cancel a reservation (owner only, or also an administrator); ask the person. Add no ownership check and no administrator override until it is settled.
- Do not decide how the requester signs in; ask the person. Call only the `identity.py` function that returns the requester or "not identified".
- Do not delete the row, add a column, or add a table.
- Do not decide whether a past or already started reservation may be cancelled; ask the person. Add no time check.
- Do not add a rule that limits how late a cancellation can be made.
- Do not put the cancellation decision in the page, and do not describe how HFS-003 looks.
- Do not add edit, move or bulk cancel.
- Do not build the reservation list endpoint (API-005) here; it belongs to UC-004.

## Traceability
Derives from: UC-003; PER-001; FR-009, FR-010; API-004; TBL-002; HFS-003; IFC-001, IFC-010, IFC-011; RUL-003, RUL-011, RUL-012, RUL-013; DEC-002, DEC-003, DEC-010; COMP-001, COMP-003, COMP-007, COMP-008; JS-008.
