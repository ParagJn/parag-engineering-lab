# Screen: HFS-002 Reservation confirmation and refusal notices

## Goal
Build the notices that tell a person the outcome of a reservation request. There are three:
- a green confirmation;
- a red refusal for a room that is already booked;
- a red refusal for a request outside weekday office hours.

HFS-002 is not a page of its own. The UI guide says its notices appear in the notice area of the page where the person acted. That page is the room-browsing page (HFS-001), because the "Reserve Room" button is there. The wireframe stacks all three notices on one drawing only to show them side by side. In the application only one notice is shown at a time, and a new one replaces the old one.

The screen turns the answer of API-003 into words the person can act on (JS-004, JS-005, JS-006). It decides nothing. The server decides every outcome (DEC-002).

## Read first
- Read `00-foundation.md` for the stack, the refusal body, the status codes and the shared rules.
- Read `01-ui-guidelines.md` for the Notice, Primary button, States, Forms and messages and Accessibility sections. This file uses them and does not repeat them.
- Read the UC-002 (Reserve a room) use case file. It builds API-003, which this screen shows the answer of.
- Read the HFS-001 and HFS-003 screen files. HFS-001 hosts the notice area used here, and HFS-003 is the target of one next-step button.

## What is on the screen
Describe the notice area from top to bottom. It sits directly under the top bar of the page where the person pressed "Reserve Room". The wireframe's own banner text "Meeting Room Booking - Reservation Status" is not built. The page keeps the normal top bar from the UI guide.

**Notice A: confirmation** (green border, green title)
1. Title: "Reservation Confirmed".
2. Sentence: "Your reservation was made successfully."
3. Details line in slate: "Room: <room name> | Date: <YYYY-MM-DD> | Start time: <HH:MM> | End time: <HH:MM>". All four values come from the answer.
4. A Primary button at the right: "View My Reservations".

**Notice B: refusal, room already booked** (red border, red title)
1. Title: "Reservation Refused - Room Already Booked".
2. Sentence: "The reservation request was refused because the room is already booked."
3. Details line in slate: the room name from the row the person chose, then "has already been claimed for this time slot by another request."
4. A Primary button at the right: "Browse Other Rooms".

**Notice C: refusal, outside office hours** (red border, red title)
1. Title: "Reservation Refused - Outside Office Hours".
2. Sentence: "The reservation request was refused because bookings are allowed only during weekday office hours."
3. Details line in slate, as Helper text: "Allowed hours: 08:00 to 18:00 Monday to Friday. Bookings outside these hours are refused."
4. A Primary button at the right: "Select Valid Time Slot".

## Components and their states
All components come from the UI guide. Use them by name.

- **Notice**
  - Two variants: confirmation (green) and refusal (red).
  - Only one is shown at a time, and a new one replaces the previous one.
  - It is empty before any reservation request.
  - A confirmation has `role="status"`. A refusal or failure has `role="alert"`.
- **Primary button** (the next-step button inside a Notice)
  - "View My Reservations" goes to HFS-003.
  - "Browse Other Rooms" goes to HFS-001. It keeps the chosen date and times and refreshes the room list.
  - "Select Valid Time Slot" puts focus on the date input of HFS-001. It keeps what the person typed.
  - Only the button of the notice shown exists.
- **Helper text**: the office-hours line in Notice C.
- **Loading text and busy state**
  - While API-003 is waiting, the "Reserve Room" button of HFS-001 is disabled.
  - The notice area is marked `aria-busy="true"`.
  - The previous notice may stay until the answer arrives. Then it is replaced.
  - No notice for the new request is shown before the server answers.
- **Unexpected failure**
  - If there is no answer, a network error or a 5xx status, show a refusal-style Notice with the sentence "Something went wrong. Please try again."
  - It has no next-step button.
  - Re-enable the "Reserve Room" button.

## What the person can do
- The person presses "Reserve Room" on a free room in HFS-001 (JS-003). The page sends the room and the chosen date, start time and end time to API-003 and waits.
- On a confirmation, the person reads the details and may press "View My Reservations" to go to HFS-003.
- On a "room already booked" refusal, the person may press "Browse Other Rooms" to choose another room or slot.
- On an office-hours refusal, the person may press "Select Valid Time Slot" to correct the date or times and send again.
- On any other refusal, the person reads the server's reason, changes their input and tries again.
- Everything works by keyboard. After a notice appears, focus stays where it was. The live region announces the notice.

## Calls it makes
- **API-003 POST /api/reservations**
  - The page sends the room identifier, the date, the start time and the end time.
  - It never sends the requester. The requester is taken on the server (RUL-011).
  - Success: 201 with a confirmation holding room, date, start time and end time (Notice A).
  - Refusal: a body `{"refused": true, "reason": "..."}` with one of these statuses:
    - 409 slot already booked, including a simultaneous request that lost (Notice B);
    - 422 outside hours, weekend or retired room (Notice C);
    - 400 missing or malformed input;
    - 401 requester not identified;
    - 404 room does not exist.
    - For 400, 401 and 404, show a red refusal Notice titled "Reservation Refused" with the server's reason and no next-step button.

No other endpoint is called by this screen. Listing rooms and availability is done by HFS-001 (API-001 and API-002).

## Messages and the rules behind them
| Message | Shown when | Rule behind it |
|---|---|---|
| Notice A, "Your reservation was made successfully." with room, date, start and end time | API-003 returns 201 | RUL-014. It is also the proof that the answer is immediate (RUL-018). The slot at 08:00 start or 18:00 end on a weekday is accepted, so this notice can show those times (RUL-006). |
| Notice B, "…because the room is already booked." | API-003 returns 409 | RUL-015, caused by RUL-001. When requests arrive together, only one gets Notice A and the rest get Notice B (RUL-002). The refused request leaves no row (RUL-003). |
| Notice C, "…because bookings are allowed only during weekday office hours." | API-003 returns 422 for a slot partly outside 08:00 to 18:00 or on Saturday or Sunday | RUL-015, caused by RUL-004 and RUL-005 |
| Refusal for a retired room: the server's reason, shown unchanged | API-003 refuses a retired room | RUL-015, caused by RUL-008 (provisional) |
| Refusal for 400, 401 or 404: the server's reason, shown unchanged | API-003 refuses for those reasons | RUL-015 |
| "Something went wrong. Please try again." | no answer, network error or 5xx | RUL-018. Nothing is left pending. The person is told to try again. |

- Show the server's `reason` text unchanged after "The reservation request was refused because ".
- The wireframe's wording in Notice B and C is the standard opening from the UI guide.
- Every request is answered at once with a confirmation or a refusal. Never show "pending" (RUL-018).

## Done when
- After a successful reservation from HFS-001, a green notice titled "Reservation Confirmed" appears. It says "Your reservation was made successfully." and shows the room name, date, start time and end time exactly as the server returned them.
- The confirmation notice has a "View My Reservations" button that opens HFS-003, and the new reservation is listed there.
- Reserving a room and slot that is already reserved shows a red notice titled "Reservation Refused - Room Already Booked" with the sentence "The reservation request was refused because the room is already booked." and a "Browse Other Rooms" button.
- Two people sending the same room and slot together get one green notice and one red "room already booked" notice. Only one reservation exists afterwards.
- A request for a slot that starts before 08:00, ends after 18:00 or falls on a Saturday or Sunday shows a red notice titled "Reservation Refused - Outside Office Hours" with the weekday office-hours sentence and a "Select Valid Time Slot" button. No reservation is created.
- A request that starts at 08:00 or ends at 18:00 on a weekday shows the green confirmation.
- "Select Valid Time Slot" puts focus on the date field and keeps the typed date and times.
- A refusal with a reason other than those above (for example a retired room) shows that reason unchanged in a red notice.
- Only one notice is visible at a time. A new answer replaces the old notice.
- While waiting for an answer, the "Reserve Room" button is disabled, and no confirmation or "pending" text appears before the answer.
- With the server stopped, a request shows "Something went wrong. Please try again." and no status code or technical text.
- A confirmation is announced as a status. A refusal is announced as an alert. Each notice and its button can be used by keyboard alone.
- The page does not send the requester, and does not check hours, weekdays or overlaps itself. Removing the page check changes no outcome, because the server decides everything.

## Do not
- Do not build a separate page or wizard step for HFS-002. The notices live in the notice area of the page where the person acted.
- Do not describe or restyle the Notice, Primary button or Helper text. Use the shared components from the UI guide, with only the palette and sizes given there.
- Do not decide in the page whether a slot is booked, in hours or on a weekday. Do not infer any outcome before the server answers.
- Do not rewrite the server's reason, and do not show status codes or technical text.
- Do not add a confirmation dialog, a pending state, a retry queue, an email or calendar message, or sound.
- Do not show the requester's identity beyond the person's own reservation details.
- Do not decide how the page tells an office-hours refusal from a retired-room refusal, since both return 422 and the design gives no separate code. Until the person answers, use Notice C for every 422 and show the server's reason. Ask the person.
- Do not decide the sign-in method, who may cancel, the slot length, the four-hour maximum, public holidays, the time zone or whether a past slot may be booked. Ask the person.
- Do not build the cancellation confirmation. That belongs to HFS-003.

## Traceability
Derives from: HFS-002; JS-003, JS-004, JS-005, JS-006; UC-002; API-003; RUL-001, RUL-002, RUL-003, RUL-004, RUL-005, RUL-006, RUL-008, RUL-011, RUL-014, RUL-015, RUL-018; IFC-001; COMP-001; DEC-002, DEC-010.
