# Screen file: HFS-001 Browse and reserve rooms

## Goal
Build the staff screen where a person sees the bookable rooms, picks a date and time slot, sees which rooms are free or reserved for it, and reserves a free room. It is the staff landing page, in `app/static/staff/` (COMP-001). The page collects input and shows the server's answer. It decides nothing about hours, weekdays, overlaps or room status (DEC-002). Every call waits for its answer and nothing is left pending (DEC-010).

The screen serves journey steps JS-001, JS-002 and JS-003. The confirmation and refusal notices of JS-004, JS-005 and JS-006 appear in this page's notice area. They are the HFS-002 notices, not a separate page.

## Read first
- Read `00-foundation.md` for the stack, the pages folders, the JSON conventions and the refusal body with its status codes.
- Read `01-ui-guidelines.md` for the page frame, navigation, the four states, form and message wording and the shared components. This file names those components and does not describe them again.
- Read the use case files for UC-001 (browse rooms and availability) and UC-002 (reserve a room). They settle the request field and parameter names and the server behaviour behind API-001, API-002 and API-003. Use their names exactly.

## What is on the screen
From top to bottom:

1. **Top bar** with the title "Meeting Room Booking". On the right are two **Nav links**: "Browse Rooms" (current) and "My Reservations" (other, going to HFS-003).
2. **Notice area**, empty until a reservation request returns an answer.
3. **Panel for choosing a slot**, with no heading. It holds one row of **Form fields**, in this order:
   - "Date (Mon-Fri):", a date input shown as `YYYY-MM-DD`.
   - "Start:", a time input shown as `HH:MM`.
   - "End:", a time input shown as `HH:MM`.
   - One **Primary button**, "Check Availability".

   Under the row is **Helper text**: "Office hours: 08:00 to 18:00 on weekdays. Floors 2 to 4." The label says Mon-Fri only as a hint. The page does not check the weekday.
4. **Panel "Bookable Rooms"**, holding one **Data table** with the columns Room Name, Availability and Action. One row is shown per room.
   - The design stores no floor for a room, so the table has no Floor column. The wireframe shows one; do not fill it with invented data. If the person wants it, ask them.

## Components and their states
**Slot form.** The date, start and end fields start empty. Do not pre-fill them with a guessed date or slot. "Check Availability" is disabled while any call from this page is running.
- Editing the date, start or end after a check returns every row's Availability cell to "Not checked" and removes the Reserve Room buttons. This stops a reservation being sent for a slot other than the one checked.

**Bookable Rooms area.** It uses the States wording from the UI guide.
- *Loading:* "Loading…" in place of the table while API-001 or API-002 is running. The area is marked busy.
- *Before any check:* rows come from API-001. The Availability cell reads "Not checked" in slate 11px text, and the Action cell is empty.
- *After a successful check:* rows come from API-002. Each room is in the free list or the reserved list. Retired rooms never appear (RUL-013).
- *Empty:* "No rooms are available." if API-001 returns no rooms. "No rooms to show for this slot." if API-002 returns neither free nor reserved rooms. No header row is shown.
- *Error:* a refusal is shown in the notice area and the table keeps its last content. An unexpected failure shows "Something went wrong. Please try again." as in the guide.

**Row, free.** The Availability cell shows a **Status pill** "Free" (green). The Action cell shows a **Primary button** "Reserve Room", with `aria-label` "Reserve <room name> on <date> from <start> to <end>".

**Row, reserved.** The Availability cell shows a **Status pill** "Reserved" (red). The Action cell shows the slate text "Not Available" and no button.

**Reserve Room button.** While API-003 runs it is disabled, as are all other Reserve Room buttons and "Check Availability" (RUL-018).

**Notice.** Green for a confirmation and red for a refusal, each with its next-step **Primary button** as described under Messages.

## What the person can do
1. **Open the page.** The page calls API-001 and shows the rooms with "Not checked" in the Availability cells (JS-001).
2. **Check availability.**
   - The person enters a date, a start time and an end time, then presses "Check Availability".
   - If a field is empty, the page shows "Please fill in this field." beside it and sends nothing.
   - Otherwise the page calls API-002 and replaces the table rows with the answer. Free rooms show the "Free" pill and Reserve Room button. Reserved rooms show the "Reserved" pill (JS-002).
   - If the server refuses (for example, the end is not after the start), the page shows the server's reason in a refusal Notice. The typed values stay, and the table goes back to "Not checked".
3. **Reserve a room.**
   - The person presses "Reserve Room" on a free row. The page calls API-003 with that room and the date, start and end from the last successful check (JS-003).
   - On success the page shows the confirmation Notice. It then calls API-002 again for the same slot so the room shows "Reserved" from the server's answer (RUL-013).
   - On refusal the page shows the refusal Notice and keeps the typed values. After a 409 it also calls API-002 again, so the table reflects the current state.
4. **Use a Notice button.**
   - "View My Reservations" goes to HFS-003.
   - "Browse Other Rooms" calls API-002 again for the same slot and moves focus to the table.
   - "Select Valid Time Slot" moves focus to the Date field.
5. **Go to "My Reservations"** with the Nav link. This is the only other navigation.

## Calls it makes
- **API-001 GET /api/rooms.** Called when the page opens. No input. Shows the room list with current names (RUL-017). A failure shows the unexpected-failure Notice.
- **API-002 GET /api/availability.** Called by "Check Availability", after a successful reservation, and after a 409 refusal. Input: date, start time and end time, in the form UC-001 settles. Output: the free and reserved rooms for the slot. A 400 answer is shown as a refusal with the server's reason.
- **API-003 POST /api/reservations.** Called by "Reserve Room". Input: room identifier, date, start time, end time. The page never sends the requester (RUL-011). Output on success: a confirmation with room, date, start time and end time (201). Refusals:
  - 400 input missing or malformed;
  - 401 not identified;
  - 404 room does not exist;
  - 409 room already booked;
  - 422 outside hours, weekend or retired room.

This screen calls none of API-004 to API-008.

## Messages and the rules behind them
Messages are shown in the notice area, one at a time, using the Notice wording from the UI guide. Show the server's `reason` unchanged.

| Situation | Message | Rule |
|---|---|---|
| API-003 succeeds | Green Notice. Sentence "Your reservation was made successfully." Details line: room, date, start time, end time, taken from the answer. Button "View My Reservations". | RUL-014 |
| 409, room already booked | Red Notice. "The reservation request was refused because the room is already booked." Button "Browse Other Rooms". | RUL-001, RUL-002, RUL-015 |
| 422, outside 08:00 to 18:00 | Red Notice. "The reservation request was refused because bookings are allowed only during weekday office hours." Button "Select Valid Time Slot". | RUL-004, RUL-015 |
| 422, Saturday or Sunday | Same Notice and button as the line above. | RUL-005, RUL-015 |
| 422, retired room | Red Notice with the server's reason after "The reservation request was refused because". Provisional. | RUL-008, RUL-015 |
| 400, 401 or 404 on API-003 | Red Notice with the server's reason. | RUL-015 |
| Any refused API-002 | Red Notice with the server's reason. | none; see Do not |
| No answer, network error or 5xx | "Something went wrong. Please try again." and the controls are enabled again. | RUL-018 |

Other rules behind what the screen shows:
- A "Free" pill never appears for a retired room, because the list comes from API-002 (RUL-013).
- A slot freed by a cancellation shows as "Free" on the next check (RUL-012).
- A renamed room shows its new name on the next load or check (RUL-017).
- The reservation is tied to the person by the server, not by the page (RUL-011).
- No reservation is pending. The answer is a confirmation or a refusal (RUL-018).

## Done when
- Opening the page shows the Top bar, the slot form with empty Date, Start and End fields, the helper text, and the "Bookable Rooms" table with one row per bookable room from API-001. "Browse Rooms" is the current Nav link.
- Before any check, every row shows "Not checked" and has no Reserve Room button.
- A retired room is not listed.
- Pressing "Check Availability" with an empty field sends nothing and shows "Please fill in this field." beside that field.
- Pressing it with all fields filled shows "Loading…", then rows with a "Free" pill and Reserve Room button, or a "Reserved" pill and "Not Available". The controls are disabled while it loads.
- Editing the date, start or end after a check puts the rows back to "Not checked".
- Pressing "Reserve Room" on a free row for an open weekday slot shows the green confirmation Notice with room, date, start and end. The row now shows "Reserved", and "View My Reservations" opens HFS-003, where the new reservation is listed.
- Reserving a room and slot that someone else has booked shows the red "room is already booked" Notice, keeps the typed values, and refreshes the rows.
- Reserving a slot outside 08:00 to 18:00, or on a Saturday or Sunday, shows the red "weekday office hours" Notice with the button "Select Valid Time Slot", which moves focus to the Date field.
- Changing the request in the browser tools to bypass the page checks still gets the server's refusal, and no row is stored.
- A new message replaces the previous one.
- Keyboard alone works: Tab follows the visual order, and Enter or Space presses buttons. Each Reserve Room button has a row-specific name.
- Confirmations are announced as `role="status"` and refusals as `role="alert"`.
- The page never sends a requester value.
- If the server is unreachable, the page shows "Something went wrong. Please try again." with no status code.

## Do not
- Do not check office hours, weekdays, overlaps, room status or roles in the page, and do not hide a room or button as a way of enforcing a rule (DEC-002).
- Do not show success before the server answers, and do not show a pending state (DEC-010, RUL-018).
- Do not reword the server's reason. Only add the standard opening from the guide.
- Do not add a Floor column, a capacity column or other room data; the design stores only name and status. Ask the person if they want it.
- Do not fix a slot length, a step on the time inputs, a maximum duration, a default date or a limit on how far ahead a room can be booked; ask the person.
- Do not decide whether a past slot may be reserved, or how public holidays and time zones are treated; the server decides.
- Do not build a sign-in screen or send the requester from the page; ask the person about sign-in.
- Do not call API-004 to API-008 from this page, and do not add cancel, rename or retire controls.
- Do not describe the shared components again, and do not add colours, fonts or sizes outside the UI guide.
- Do not add a confirmation dialog, a calendar view, reporting or a mobile layout.
- Do not put secrets or credentials in the page.

## Traceability
Derives from: HFS-001 (this screen); JS-001, JS-002, JS-003, JS-004, JS-005, JS-006; UC-001, UC-002; API-001, API-002, API-003; RUL-001, RUL-002, RUL-004, RUL-005, RUL-008, RUL-011, RUL-012, RUL-013, RUL-014, RUL-015, RUL-017, RUL-018; COMP-001; IFC-001, IFC-002, IFC-003; DEC-002, DEC-010; 00-foundation.md and 01-ui-guidelines.md.
