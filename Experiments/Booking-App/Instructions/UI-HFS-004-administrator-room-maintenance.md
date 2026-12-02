# Screen: HFS-004 Administrator room maintenance

## Goal
Build the one administrator page where an administrator adds a room, renames a room and retires a room (HFS-004, UC-005, UC-006, UC-007). The page only collects input and shows the server's answer. Every decision, including who is an administrator, is made on the server (DEC-002, RUL-010).

## Read first
- Read `00-foundation.md`. It fixes the stack, the folders, TBL-001, the response conventions (status codes and the refusal body) and the shared rules RUL-009, RUL-010 and RUL-017.
- Read `01-ui-guidelines.md`. It fixes the page frame, the colours and sizes, the four states, the standard wording and the shared components. This file names those components and does not describe them again.
- The behaviour behind each call is built in the use case files for UC-005 (API-006), UC-006 (API-007) and UC-007 (API-008). This file covers only what the person sees and does on the page.

Place the page in `app/static/admin/`, for example `app/static/admin/index.html`. Do not link to it from any staff page (DEC-009).

## What is on the screen
Described from top to bottom.

1. **Top bar.** The title reads "Meeting Room Booking - Room Maintenance (Admin)". There are no navigation links.
2. **Notice area.** It is empty until a call returns. It shows one Notice at a time.
3. **Add New Room panel.** The heading is "Add New Room". It holds one Form field labelled "Room Name:" and one Primary button labelled "Add Room". The confirmation appears in the notice area, not next to the button.
4. **Existing Rooms panel.** The heading is "Existing Rooms". Under it is a Data table with these columns:
   - "Current Name";
   - "Rename To", which has a text input in each row;
   - "Action", which has a Primary button "Rename" in each row;
   - "Retire Room", which has a Danger button "Retire" in each row.

   Each row is one room. Its Current Name comes from the server's answer.
5. **Retired rows.** A room retired during this visit stays in the table. Its name is shown in slate with the Status pill "Retired". The caption "History preserved" is shown in slate 11px (RUL-009, provisional). The "Rename To" input and the Rename and Retire buttons are replaced by that pill and caption.

The wireframe also shows a "Floor" input in the add form and a "Floor" column in the table. Do not build them. See Do not.

## Components and their states
- **Top bar**: as in the guide, with no Nav links.
- **Notice**: green for a confirmation, red for a refusal, as in the guide (role `status` for a confirmation, `alert` for a refusal).
- **Panel**: two, "Add New Room" and "Existing Rooms".
- **Form field "Room Name:"**:
  - *Empty*: shows helper text only.
  - *Missing value on submit*: the page stops the submit and shows "Please fill in this field." beside the field.
  - *Refused*: keeps what the person typed.
  - *After a successful add*: the field is cleared.
- **Primary button "Add Room"**: disabled while its call is waiting for an answer.
- **Data table "Existing Rooms"**:
  - *Loading*: the table is replaced by "Loading…".
  - *Empty*: the table is replaced by "There are no rooms yet."
  - *Loaded*: one row per room.
  - *Unexpected failure*: a refusal-style Notice reading "Something went wrong. Please try again."
- **Rename To input and Rename button** (per row):
  - *Idle*: the input is empty or holds what the person typed.
  - *Waiting*: the row's controls are disabled.
  - *After success*: the row shows the new name and the input is cleared.
  - *After a refusal*: the typed name is kept.
- **Danger button "Retire"** (per row): acts at once with no second confirmation. It is disabled while its call waits. On success, the row becomes a retired row (see above).
- **Status pill "Retired"**: slate, with the word shown.
- **Loading text**: "Loading…" while the room list is requested.

## What the person can do
1. **Open the page.** It requests the room list and shows it in the Existing Rooms table.
2. **Add a room.** The person types a room name and presses "Add Room". On success the new room is added to the table with the name and identifier from the answer, and a confirmation appears.
3. **Rename a room.** The person types a new name in a row's "Rename To" input and presses "Rename". On success the row shows the new name from the answer (RUL-017). The room keeps its identifier (RUL-009).
4. **Retire a room.** The person presses "Retire" in a row. On success the row becomes a retired row and a confirmation appears. The room is no longer offered for new reservations (RUL-008, provisional, enforced by the server).
5. **Be refused.** If the server refuses, the page shows the reason in a refusal Notice and changes nothing in the table. A hidden or disabled control is never the protection, so the page always sends the call and shows the answer.

## Calls it makes
- **API-001** `GET /api/rooms`. Called on page load, and again after an add, to fill the table. It returns each bookable room with its identifier and current name. Retired rooms are not in the answer.
  - The design has no administrator endpoint that lists retired rooms. Use API-001 as it is and add no endpoint.
- **API-006** `POST /api/admin/rooms`. Input: JSON with the room name in the field `name`. Success: 201 with the new room's identifier and name. Errors: 400 name missing, 401 not identified, 403 not an administrator.
- **API-007** `PATCH /api/admin/rooms/{room_id}`. Input: JSON with the new name in the field `name`; the room identifier is in the path. Success: 200 with the room's identifier and new name. Errors: 400 name missing, 401, 403, 404 room does not exist.
- **API-008** `POST /api/admin/rooms/{room_id}/retire`. Input: the room identifier in the path, no body. Success: 200 with a confirmation that the room is retired. Errors: 401, 403, 404.

The page never sends who the requester is (RUL-011). Every call waits for its answer (DEC-010).

## Messages and the rules behind them
All messages use the Notice. Show the server's `reason` unchanged.

| When | Message | Rule |
|---|---|---|
| API-006 succeeds | Green Notice: "Room added." with the room's name from the answer | RUL-010 (only an administrator reaches it) |
| API-007 succeeds | Green Notice: "Room renamed." with the new name from the answer. The row and the room list show the new name. | RUL-017, RUL-009 |
| API-008 succeeds | Green Notice: "Room retired." with the room's name. The row is marked "Retired" and "History preserved". | RUL-009, RUL-008 (both provisional) |
| 403 on any of the three calls | Red Notice with the server's reason. The table is unchanged. | RUL-010 |
| 401 on any call | Red Notice with the server's reason. No sign-in screen is built. | RUL-010 |
| 400 name missing | Red Notice with the server's reason. The typed value is kept. | Not applicable (response conventions in the foundation) |
| 404 room does not exist | Red Notice with the server's reason. | Not applicable (response conventions in the foundation) |
| Empty field before sending | "Please fill in this field." beside the field, with no call made | Not applicable (UI guide wording) |
| No answer, network error or 5xx | Red Notice: "Something went wrong. Please try again." | Not applicable (UI guide wording) |

## Done when
- Opening the page shows the title "Meeting Room Booking - Room Maintenance (Admin)", the "Add New Room" panel and the "Existing Rooms" panel.
- While the room list loads, the table area shows "Loading…". When there are no rooms, it shows "There are no rooms yet."
- The room names in the table match what API-001 returns, one row per room, each with a "Rename To" input, a "Rename" button and a "Retire" button.
- Pressing "Add Room" with an empty name shows "Please fill in this field." and sends nothing.
- As an administrator, adding a room named "Room 4.2" shows the green "Room added." Notice with that name, and the room appears in the table.
- As an administrator, renaming "Room 2.1" to "Room 2.1 West" shows "Room renamed.". The row shows the new name, and the staff room list and the availability answer show the new name too (RUL-017).
- As an administrator, pressing "Retire" on a room shows "Room retired.". The row shows the "Retired" pill and "History preserved", and has no Rename or Retire button.
- After a retirement, a staff member's room list and free-room list no longer offer that room.
- As a non-administrator, add, rename and retire each show a red Notice with the server's reason, and the table is unchanged (RUL-010).
- A refused add or rename keeps the typed text in the field.
- A control is disabled while its call waits, and a second press during the wait sends nothing.
- Everything works by keyboard alone. Row buttons have names that identify their row, such as "Rename Room 2.1" and "Retire Room 2.1". A confirmation is announced politely and a refusal is announced at once.
- The page shows no status code, no stack trace and no database text.

## Do not
- Do not build the "Floor" input or the "Floor" column shown in the wireframe. The design stores no floor, and API-006 takes only the room name. Do not decide whether a room holds a floor or capacity; ask the person.
- Do not add an endpoint or a table to list retired rooms or their history. Do not decide how earlier retired rooms are listed; ask the person. Only rooms retired during the current visit are shown as retired.
- Do not show "History preserved" as a link, a history list or any detail beyond that caption.
- Do not decide what happens to future reservations when a room is retired, what happens when a retired room is retired again, or whether room names must be unique; ask the person. Show the server's answer as it is.
- Do not add a confirmation dialog before "Retire".
- Do not check the administrator role, the name or any booking rule in the page. The server decides (DEC-002).
- Do not build a sign-in screen or decide how administrators are identified; ask the person.
- Do not add a link to this page from any staff page, and do not add staff navigation to it.
- Do not add a colour, font or size outside the UI guide. Do not describe or repeat shared components here.
- Do not put secrets or credentials in the page.

## Traceability
Derives from: HFS-004 (this screen); JS-009, JS-010, JS-011; UC-005, UC-006, UC-007; API-001, API-006, API-007, API-008; TBL-001; RUL-008, RUL-009, RUL-010, RUL-011, RUL-017; COMP-002, COMP-006; IFC-005; DEC-002, DEC-009, DEC-010.
