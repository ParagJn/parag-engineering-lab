# UI guide: Meeting Room Booking

## Goal
This guide holds what the four screens share, so each screen file can point here instead of repeating it. It covers the page frame and navigation, loading, empty and error states, form and message wording, the shared components, and keyboard and screen-reader rules. It covers HFS-001, HFS-002, HFS-003 and HFS-004. It describes no single screen. Each screen file says what is on its screen and which endpoints it calls.

The pages only collect input and show the answer. Every decision is made on the server (DEC-002), and every call waits for its answer (DEC-010). Nothing in this guide lets a page decide whether a request is allowed.

The foundation (00-foundation.md) already fixes the stack, the pages folders and the refusal body `{"refused": true, "reason": "..."}`. This guide does not repeat them.

## Layout and navigation
**Page frame.** Every page is plain HTML, CSS and JavaScript served from `app/static/`. Staff pages go in `app/static/staff/` (COMP-001). Administrator pages go in `app/static/admin/` (COMP-002). Both sets share one stylesheet and one script for the shared components, and the administrator pages stay in their own folder (DEC-009). Every page has, from top to bottom:
1. A full-width **top bar** in deep navy `#1e3a8a`, holding the application title "Meeting Room Booking" in white at 15px bold. On the administrator page the title ends with " - Room Maintenance (Admin)".
2. A **notice area** directly under the top bar, empty until a request returns a confirmation or a refusal.
3. The **content area**, made of white panels with a 1px slate `#64748b` border and rounded corners.

**Navigation.**
- Staff pages carry two links on the right of the top bar: "Browse Rooms" (HFS-001) and "My Reservations" (HFS-003).
- The link for the current page is filled interactive blue `#2563eb` with white text. The other link is white with slate border and navy text.
- Next-step buttons inside notices (see Shared components) are the only other navigation on the staff pages. They go to HFS-001 or HFS-003.
- HFS-002 notices appear in the notice area of the page where the person acted. They are not a separate sign-in or wizard step.
- The administrator page is reached by its own address in `app/static/admin/`. Staff pages show no link to it. Hiding it is not a security measure: the server refuses every administrator call (RUL-010).

**Style values shared by all pages.** Use these from DES-HF-001 and no others.

| Use | Value |
|---|---|
| Brand bar, headings, body text | navy `#1e3a8a` |
| Primary buttons, active link | blue `#2563eb` |
| Success, "Free" | green `#16a34a` |
| Refusal, cancel and retire controls | red `#dc2626` |
| Borders, table headers, helper text, retired items | slate `#64748b` |
| Backgrounds, button labels | white `#ffffff` |

- Font family: sans-serif.
- Type sizes: 10px captions and badges, 11px body text, table content, labels and buttons, 13px section headings and notice titles, 15px page title.
- Define the colours and sizes once as CSS variables in the shared stylesheet. Screen files use them by name.

## States
Every area that shows server data has four states. Use the same wording on every screen. A screen file names only its own area and its own empty text where this guide does not already give it.

- **Loading.** The area shows the text "Loading…" in slate 11px until the call returns.
  - The control that started the call is disabled until the answer arrives. This stops a second submit and fits the rule that no request is queued or left pending (RUL-018).
  - Never show a result before the server has answered. Never assume success.
- **Loaded with content.** The area shows the server's answer exactly. Rooms, names, dates and times come from the answer, not from earlier page content (RUL-013, RUL-017).
- **Empty.** The area shows one slate sentence and no table header row.
  - Room list: "No rooms are available."
  - My reservations: "You have no reservations."
  - Free and reserved rooms for a slot: "No rooms to show for this slot."
  - Existing rooms (administrator): "There are no rooms yet."
- **Error.** Two kinds exist, and they read differently.
  - A **refusal** is an answer carrying `refused: true` and a `reason`. Show it in a refusal notice (see Forms and messages). The page stays usable and keeps what the person typed.
  - An **unexpected failure** is no answer, a network error, or a 5xx status. Show a refusal-style notice reading "Something went wrong. Please try again." and re-enable the control. Do not show status codes, stack traces or database text.
- A 401 (requester not identified) is shown as an ordinary refusal with the server's reason. A 403 (not an administrator) is shown the same way, and the administrator controls do nothing more. Do not design a sign-in page or screen; the sign-in method is not settled (see Do not).

## Forms and messages
**Forms.**
- Each input has a visible label above or beside it, in navy 11px bold. Labels end with a colon in the wireframes; keep that style.
- A form has one primary button, in blue. Its label is a verb phrase such as "Check Availability" or "Add Room".
- The page sends only what the person entered or chose. It never sends the requester, which comes from `identity.py` (RUL-011).
- Dates are entered and shown as `YYYY-MM-DD` and times as `HH:MM`. Use plain text or standard date and time inputs. Do not fix a step or slot length, because it is not settled.
- The page may show helper text, such as the office hours, in slate 10px. The page does not check hours, weekdays, overlaps or roles. The server's answer is the only decision (DEC-002).
- Before sending, the page may only stop a submit that has an empty required field. It then shows "Please fill in this field." beside that field. Any other invalid input is left to the server's 400 answer.
- Keep the person's input after a refusal so they can change it and send again.

**Messages.** Every message appears in the notice area as one Notice (see Shared components). Its first line is a title, its second line is the sentence below, and an optional slate line gives details.
- **Confirmation of a reservation** (RUL-014). The sentence is "Your reservation was made successfully." The details line gives room, date, start time and end time, all taken from the answer.
- **Refusal of a reservation** (RUL-015). The title says the reservation was refused. The sentence is "The reservation request was refused because " followed by the reason. Show the server's `reason` text unchanged and never rewrite it. Use these standard openings so the person can tell the cases apart:
  - room already booked: "…because the room is already booked."
  - outside hours or weekend: "…because bookings are allowed only during weekday office hours."
  - Other refusals, such as a retired room or a missing room, show the server's reason as it is.
- **Cancellation.** The sentence is "Reservation cancelled. The room is now free for this slot." A failed cancellation shows the server's reason.
- **Room maintenance.** Confirmations name the room and the action, for example "Room added.", "Room renamed." or "Room retired." They show the room's name from the answer. A refusal shows the server's reason (RUL-010).
- A new message replaces the previous one in the notice area. Only one is shown at a time.
- Messages never carry personal detail beyond the person's own reservation data.

## Shared components
Each screen file names these components and does not describe them again. Their sizes and colours come from the table in Layout and navigation.

- **Top bar.** The navy bar with the title and, on staff pages, the two navigation links.
- **Nav link.** A rounded button-like link. States: current (blue, white text) and other (white, slate border, navy text).
- **Panel.** A white container with a slate border, a 13px bold navy heading, and a horizontal divider under the heading.
- **Data table.** Column headers in slate 11px bold, a divider line under the headers and between rows, and body text in navy 11px. A row never wraps its action button onto a second line at normal widths. Empty and loading states replace the table (see States).
- **Primary button.** Blue with white 11px bold label. Used for submit and next-step actions. Disabled state: reduced opacity and no pointer action.
- **Danger button.** Red with white 11px bold label. Used for "Cancel Booking" and "Retire". It acts at once and asks for no second confirmation unless the screen file says so. Do not add a confirmation step the design does not give.
- **Status pill.** A small rounded badge, white background, 1px border, 10px bold text. "Free" is green. "Reserved" is red. "Retired" is slate. The text always states the status. Colour is never the only sign.
- **Notice.** A white panel with a 2px border, a 13px bold title and an 11px sentence.
  - Green border and green title for a confirmation. Red border and red title for a refusal.
  - It may hold one primary button for the next step, aligned to the right of the panel (for example "View My Reservations" after a confirmation, "Browse Other Rooms" after a double-booking refusal, "Select Valid Time Slot" after an hours refusal).
- **Form field.** A label, an input with a 1px slate border and rounded corners, and an optional inline message line under it.
- **Helper text.** Slate 10px text under a form, such as the office hours.
- **Loading text.** The slate "Loading…" line described in States.

## Accessibility
No source sets an accessibility standard, a supported browser list or a device list. These are open questions in REQ-NF-001. Do not claim a conformance level. Apply the following basic rules to every page:

- Use real HTML elements: `button` for actions, `a` for links, `table` with `th` for tables, `label` linked to its input, `h1` for the page title and `h2` for panel headings.
- Everything works by keyboard alone. Tab order follows the visual order from top to bottom. Enter or Space activates a button. A visible focus outline is never removed.
- The notice area is a live region. A confirmation is announced politely (`role="status"`). A refusal or failure is announced at once (`role="alert"`).
- When a request starts, mark the area busy (`aria-busy="true"`) and clear it when the answer arrives.
- Status is never shown by colour alone. Pills carry text, notices carry a title, and a retired room is marked with the word "Retired".
- Buttons repeated in table rows have a name that identifies their row, for example an `aria-label` such as "Cancel booking for Room 2.1 on 2026-10-12". Use the room name and date from the row.
- Text contrast must stay readable: use the palette above only, with white text on blue, red and navy, and navy or slate text on white.
- Error text for a field sits next to the field and is linked to it with `aria-describedby`.

## Do not
- Do not describe any one screen's layout here, and do not repeat the foundation's stack, tables or response codes.
- Do not add a colour, font or type size outside the palette and scale above.
- Do not put any booking, office-hours, overlap or administrator decision in a page. A hidden or disabled control is not a security measure (DEC-002, RUL-010).
- Do not queue a request, show a pending reservation, or show success before the server answers (DEC-010, RUL-018).
- Do not reword the server's refusal reason into something different, and do not show status codes or technical text to the person.
- Do not decide the sign-in method or build a sign-in screen; ask the person (IFC-004 and IFC-006 leave the form of sign-in open).
- Do not decide who may cancel a reservation, the slot length, the four-hour maximum, public holidays, the time zone, or whether a past slot may be booked; ask the person. Do not fix any of these in the pages.
- Do not decide an accessibility standard or browser support level; ask the person.
- Do not add a confirmation dialog, a calendar view, charts, reporting, or a mobile layout. They are not in the design or are out of scope.
- Do not put secrets or credentials in any page.

## Traceability
Derives from: HFS-001, HFS-002, HFS-003, HFS-004 (the screens it covers); JS-001, JS-002, JS-003, JS-004, JS-005, JS-006, JS-007, JS-008, JS-009, JS-010, JS-011; UC-001, UC-002, UC-003, UC-004, UC-005, UC-006, UC-007; COMP-001, COMP-002; IFC-001, IFC-002, IFC-003, IFC-005; DEC-002, DEC-009, DEC-010; RUL-010, RUL-011, RUL-013, RUL-014, RUL-015, RUL-017, RUL-018.
