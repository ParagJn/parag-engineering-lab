# Screen: HFS-003 My reservations and cancellation

## Goal
Build the staff page where a person sees the reservations they have made and cancels one they no longer need. It serves UC-004 (view own reservations) and UC-003 (cancel a reservation), and the journey steps JS-007 and JS-008. The page only shows the server's answers and sends the person's choices. It decides nothing (DEC-002). It belongs to the staff pages (COMP-001) and goes in `app/static/staff/`.

## Read first
- Read `00-foundation.md` for the stack, the folders, the response conventions and the refusal body.
- Read `01-ui-guidelines.md` for the page frame, the four states, the wording of messages and the shared components. This file uses the guide's component names and does not describe them again.
- The endpoints this screen calls are built by the use case files for UC-004 (API-005) and UC-003 (API-004). Build against their contracts in the foundation and the low-level design. If those endpoints do not exist yet, stop and say so; do not write them in this task.

## What is on the screen
Described from top to bottom.

1. **Top bar.** The shared Top bar with the title "Meeting Room Booking". On the right are two Nav links: "Browse Rooms" (state: other, goes to HFS-001) and "My Reservations" (state: current).
2. **Notice area.** Directly under the top bar. It is empty when the page opens. After a cancellation it holds one green confirmation Notice. When a request is refused or fails it holds one red Notice.
3. **My Reservations panel.** One Panel headed "My Reservations". It holds the Data table, or the loading text, or the empty sentence.
   - The table has these columns, left to right: Room, Date, Start, End, Action.
   - Each row is one reservation from the server's answer. The room shows in bold. The date shows as `YYYY-MM-DD` and the times as `HH:MM`.
   - The Action cell of every row holds one Danger button labelled "Cancel Booking".
   - Rows are separated by divider lines, as the guide describes for the Data table.
   - The wireframe also has a "Floor" column. The design stores no floor for a room (TBL-001) and API-005 returns none. Do not add a Floor column or invent a floor value. Do not decide how floor is held; ask the person.

## Components and their states
| Component | Where | States on this screen |
|---|---|---|
| Top bar | top | one state |
| Nav link "Browse Rooms" | top bar | other |
| Nav link "My Reservations" | top bar | current |
| Notice | notice area | none shown; confirmation (green); refusal or failure (red) |
| Panel "My Reservations" | content | holds one of the four area states below |
| Loading text | inside the panel | shown from page open until API-005 answers |
| Data table | inside the panel | loaded with at least one row |
| Danger button "Cancel Booking" | each row | ready; disabled while that row's cancellation is waiting for its answer |

The panel has the four states from the guide:
- **Loading:** the text "Loading…". The panel is marked busy.
- **Loaded with content:** the table, built only from the API-005 answer.
- **Empty:** the sentence "You have no reservations." and no table header row.
- **Error:** a refusal Notice for a refusal, or the "Something went wrong. Please try again." Notice for an unexpected failure. The panel shows no table in these cases.

## What the person can do
1. **Open the page.** The page calls API-005 at once and shows the loading text until the answer arrives. It then shows the table or the empty sentence.
2. **Cancel a reservation.** The person presses "Cancel Booking" in a row.
   - The page disables that button and calls API-004 with that row's reservation identifier. It asks for no second confirmation (guide: Danger button).
   - On success, the page shows the cancellation confirmation Notice, then calls API-005 again and redraws the panel from the new answer. The cancelled reservation is not in the new list unless the server returns it. The page does not remove rows by itself, and it does not decide whether a cancelled row should be shown.
   - On a refusal, the page shows the refusal Notice with the server's reason, re-enables the button, and leaves the rows as they were. If the refusal is 404 (reservation does not exist or is already cancelled), it also calls API-005 again so a stale row disappears.
3. **Go to Browse Rooms.** The person uses the "Browse Rooms" Nav link to reach HFS-001.
4. **Arrive from a notice.** The "View My Reservations" button in a confirmation Notice on HFS-001 leads here (HFS-002). Nothing else is needed for that on this screen.

The page never sends the requester. The server takes it from `identity.py` (RUL-011). The page does not check who owns a reservation. It shows only what API-005 returns (RUL-016) and does not add an ownership check to the cancel action, because who may cancel is not settled.

## Calls it makes
- **API-005 GET /api/reservations/mine**
  - Input: none.
  - Output: the requester's reservations, each with reservation identifier, room, date, start time and end time.
  - Error: 401 when the requester is not identified.
  - Called when the page opens and after a cancellation attempt that succeeded or returned 404.
- **API-004 DELETE /api/reservations/{reservation_id}**
  - Input: the reservation identifier from the row, in the path.
  - Output: a confirmation that the reservation is cancelled.
  - Errors: 401 requester not identified; 404 the reservation does not exist or is already cancelled.
  - Called when the person presses "Cancel Booking".

Show the room as the API-005 answer gives it. Do not call API-001 or any other endpoint to look up room names, because API-001 leaves out retired rooms.

## Messages and the rules behind them
Every message goes in the notice area as one Notice, and a new one replaces the old one (guide: Forms and messages).

| When | Message shown | Rule or source behind it |
|---|---|---|
| API-004 succeeds | Green Notice. Title "Confirmation". Sentence "Reservation cancelled. The room is now free for this slot." | RUL-012: the slot is free again after cancellation. RUL-018: the answer arrives at once, nothing is pending. |
| API-004 returns a refusal (401 or 404) | Red Notice with the server's `reason` unchanged | API-004 error cases. RUL-015 covers reservation requests, not cancellations, so the page does not use its opening words here. |
| API-005 returns 401 | Red Notice with the server's `reason` unchanged. The panel shows no table. | API-005 error case. No sign-in page is built. |
| API-005 returns an empty list | Panel sentence "You have no reservations." (not a Notice) | RUL-016: the list holds only the requester's reservations. |
| API-005 returns reservations | The table, with the rows exactly as returned | RUL-016, RUL-017 (the room name shown is the current name from the answer) |
| No answer, network error or 5xx | Red Notice "Something went wrong. Please try again." The control is re-enabled. | DEC-010: the page never assumes success. |

The page never shows a success message before the server has answered (RUL-018).

## Done when
- The page opens at an address in `app/static/staff/` and shows the Top bar with "Browse Rooms" (other) and "My Reservations" (current).
- While the list is being fetched, the panel shows "Loading…" and nothing else.
- With reservations present, the panel shows a table with the columns Room, Date, Start, End and Action, and one row per reservation returned by API-005.
- No Floor column and no invented floor value appears.
- Every row has a red "Cancel Booking" button whose accessible name includes the room and date, for example "Cancel booking for Room 2.1 on 2026-10-12".
- A person with no reservations sees "You have no reservations." and no table header row.
- Reservations made by another person are never shown on the page.
- Pressing "Cancel Booking" disables that button until the server answers.
- After a successful cancellation, a green Notice reads "Reservation cancelled. The room is now free for this slot." and the list is reloaded from API-005.
- After the reload, the same room and slot can be reserved again from HFS-001 (RUL-012).
- Cancelling a reservation that is already cancelled shows a red Notice with the server's reason, and the list is reloaded.
- If the requester is not identified, the page shows the server's reason in a red Notice and no table.
- If the server cannot be reached, the page shows "Something went wrong. Please try again." and no status code or technical text.
- A confirmation Notice is announced politely and a refusal Notice at once (`role="status"` and `role="alert"`).
- The whole page can be used with the keyboard only.
- The "Browse Rooms" link leads to HFS-001.

## Do not
- Do not describe or restyle the shared components. Use the guide's names and the shared stylesheet.
- Do not decide in the page whether a reservation may be cancelled, whether it is in the past, or who owns it. Do not decide who may cancel (owner only, or also an administrator); ask the person.
- Do not decide whether cancelled or past reservations appear in the list; show what API-005 returns and filter nothing. Ask the person.
- Do not add a Floor column, a confirmation dialog, a sort or filter control, editing or moving of a reservation, or a calendar view.
- Do not remove or change rows on the page before the server has answered.
- Do not send the requester identifier from the page.
- Do not build a sign-in page or decide the sign-in method.
- Do not add an endpoint, a table or a rule. Do not call any endpoint other than API-005 and API-004.
- Do not put secrets or credentials in the page.

## Traceability
Derives from: HFS-003 (this screen); JS-007, JS-008; UC-003, UC-004; API-004, API-005; RUL-011, RUL-012, RUL-015 (excluded for cancellations, as stated above), RUL-016, RUL-017, RUL-018; COMP-001; IFC-001; DEC-002, DEC-010; the shared components and states in `01-ui-guidelines.md`.
