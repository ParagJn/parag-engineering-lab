# Acceptance tests: Meeting Room Booking

## Goal
Prove, by calling the running application over HTTP, that API-001 to API-008 and the rules RUL-001 to RUL-018 behave as the design says. The tests use only pytest and the Python standard library. They do not depend on how the tool structured its code. The screens (HFS-001 to HFS-004) are not tested here; they are checked by using the application, as each use case's "Done when" says.

## How to run the tests
1. Start the application as 00-foundation.md describes.
2. Install pytest (`pip install pytest`).
3. Set these environment variables:
   - `APP_BASE_URL`: the address of the running application. The default is `http://127.0.0.1:8000`.
   - `APP_ADMIN_HEADERS`, `APP_STAFF_A_HEADERS`, `APP_STAFF_B_HEADERS`: each a JSON object of HTTP headers that make the identity module (COMP-007) treat the caller as an administrator, or as one of two different staff members. The design does not settle how users sign in, so the person running the tests supplies headers the identity module accepts. A request sent with no headers must count as "not identified". A test is skipped when the variable it needs is missing.
4. Save the code blocks below, in order, as one file, `tests/test_acceptance.py`, and run `pytest -v tests/test_acceptance.py`.
5. Every test creates its own room through API-006 with a unique name, so tests do not depend on each other or on existing data. Dates are weekdays about six weeks ahead.

## What the tests check
Endpoints:
- API-001 GET /api/rooms: bookable rooms with current names; retired rooms left out.
- API-002 GET /api/availability: free and reserved lists, touching slots, 400 on bad input.
- API-003 POST /api/reservations: 201 confirmation and the 400, 401, 404, 409 and 422 refusals.
- API-004 DELETE /api/reservations/{reservation_id}: 200, 400, 401, 404.
- API-005 GET /api/reservations/mine: own reservations only, order, 401.
- API-006 POST /api/admin/rooms: 201, 400, 401, 403.
- API-007 PATCH /api/admin/rooms/{room_id}: 200, 400, 401, 403, 404.
- API-008 POST /api/admin/rooms/{room_id}/retire: 200, 401, 403, 404, check order.

Rules: RUL-001 to RUL-018, each named in a test below.

Block 1: helpers, then tests for API-001, API-002, API-006, API-007 and the rules RUL-009, RUL-010, RUL-013, RUL-017.

```python
import json
import os
import threading
import uuid
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest

BASE = os.environ.get("APP_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
NOROOM = 987654321


def _person(var):
    raw = os.environ.get(var)
    if not raw:
        pytest.skip(var + " is not set")
    return json.loads(raw)


@pytest.fixture(scope="session")
def admin():
    return _person("APP_ADMIN_HEADERS")


@pytest.fixture(scope="session")
def alice():
    return _person("APP_STAFF_A_HEADERS")


@pytest.fixture(scope="session")
def bob():
    return _person("APP_STAFF_B_HEADERS")


def call(method, path, body=None, who=None):
    headers = {"Accept": "application/json"}
    headers.update(who or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            status, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        status, raw = e.code, e.read()
    try:
        return status, json.loads(raw.decode() or "null")
    except ValueError:
        return status, None


def day(offset=0):
    d = date.today() + timedelta(days=42)
    while d.weekday() != 0:
        d += timedelta(days=1)
    return (d + timedelta(days=offset)).isoformat()  # 0..4 weekdays, 5 Sat, 6 Sun


def refused(p):
    return isinstance(p, dict) and p.get("refused") is True and bool(p.get("reason"))


def items(p, key):
    return p.get(key, []) if isinstance(p, dict) else (p or [])


def new_room(admin):
    name = "T-" + uuid.uuid4().hex[:8]
    s, p = call("POST", "/api/admin/rooms", {"name": name}, admin)
    assert s == 201, (s, p)
    return p["room_id"], name


def reserve(who, room, d, start, end, extra=None):
    body = {"room_id": room, "date": d, "start_time": start, "end_time": end}
    body.update(extra or {})
    return call("POST", "/api/reservations", body, who)


def mine(who, room=None):
    s, p = call("GET", "/api/reservations/mine", None, who)
    assert s == 200, (s, p)
    rows = items(p, "reservations")
    return [r for r in rows if room is None or r["room_id"] == room]


def state(who, room, d, start, end):
    s, p = call("GET", "/api/availability?date=%s&start=%s&end=%s" % (d, start, end), None, who)
    assert s == 200, (s, p)
    return (room in {r["room_id"] for r in p["free"]},
            room in {r["room_id"] for r in p["reserved"]})


def retire(who, room):
    return call("POST", "/api/admin/rooms/%s/retire" % room, None, who)


def test_lists_bookable_rooms_with_current_name_API_001(admin, alice):
    room, name = new_room(admin)
    s, p = call("GET", "/api/rooms", None, alice)
    assert s == 200
    assert [r["name"] for r in items(p, "rooms") if r["room_id"] == room] == [name]


def test_hides_retired_room_API_001(admin, alice):
    room, _ = new_room(admin)
    assert retire(admin, room)[0] == 200
    s, p = call("GET", "/api/rooms", None, alice)
    assert all(r["room_id"] != room for r in items(p, "rooms"))


def test_free_and_reserved_lists_API_002(admin, alice, bob):
    a, _ = new_room(admin)
    b, _ = new_room(admin)
    d = day()
    assert reserve(alice, a, d, "09:00", "10:00")[0] == 201
    assert state(bob, a, d, "09:00", "10:00") == (False, True)
    assert state(bob, a, d, "09:30", "10:30") == (False, True)
    assert state(bob, b, d, "09:00", "10:00") == (True, False)


def test_touching_slots_are_free_API_002(admin, alice):
    room, _ = new_room(admin)
    d = day()
    assert reserve(alice, room, d, "09:00", "10:00")[0] == 201
    assert state(alice, room, d, "10:00", "11:00") == (True, False)
    assert state(alice, room, d, "08:00", "09:00") == (True, False)


@pytest.mark.parametrize("query", [
    "start=09:00&end=10:00",
    "date=not-a-date&start=09:00&end=10:00",
    "date=%D&start=9am&end=10:00",
    "date=%D&start=09:00",
    "date=%D&start=10:00&end=09:00",
    "date=%D&start=10:00&end=10:00",
])
def test_rejects_invalid_input_API_002(alice, query):
    s, p = call("GET", "/api/availability?" + query.replace("%D", day()), None, alice)
    assert s == 400 and refused(p)


def test_retired_room_never_free_RUL_013(admin, alice):
    room, _ = new_room(admin)
    d = day()
    assert state(alice, room, d, "09:00", "10:00") == (True, False)
    assert retire(admin, room)[0] == 200
    assert state(alice, room, d, "09:00", "10:00") == (False, False)


def test_availability_follows_current_data_RUL_013(admin, alice):
    room, _ = new_room(admin)
    d = day()
    assert state(alice, room, d, "13:00", "14:00") == (True, False)
    assert reserve(alice, room, d, "13:00", "14:00")[0] == 201
    assert state(alice, room, d, "13:00", "14:00") == (False, True)


def test_adds_room_API_006(admin, alice):
    s, p = call("POST", "/api/admin/rooms", {"name": "T-" + uuid.uuid4().hex[:8]}, admin)
    assert s == 201 and p["room_id"] is not None and p["name"]
    s2, p2 = call("POST", "/api/admin/rooms", {"name": "T-" + uuid.uuid4().hex[:8]}, admin)
    assert s2 == 201 and p2["room_id"] != p["room_id"]


def test_new_room_can_be_reserved_API_006(admin, alice):
    room, _ = new_room(admin)
    assert reserve(alice, room, day(), "10:00", "11:00")[0] == 201


def test_add_unidentified_is_401_API_006():
    s, p = call("POST", "/api/admin/rooms", {"name": "T-x"}, None)
    assert s == 401 and refused(p)


def test_add_by_staff_is_403_RUL_010(alice):
    s, p = call("POST", "/api/admin/rooms", {"name": "T-" + uuid.uuid4().hex[:8]}, alice)
    assert s == 403 and refused(p)


@pytest.mark.parametrize("body", [{}, {"name": ""}, {"name": "   "}])
def test_add_rejects_blank_name_API_006(admin, body):
    s, p = call("POST", "/api/admin/rooms", body, admin)
    assert s == 400 and refused(p)


def test_rename_keeps_id_and_shows_everywhere_RUL_017(admin, alice):
    room, _ = new_room(admin)
    d = day()
    assert reserve(alice, room, d, "09:00", "10:00")[0] == 201
    new = "R-" + uuid.uuid4().hex[:8]
    s, p = call("PATCH", "/api/admin/rooms/%s" % room, {"name": new}, admin)
    assert s == 200 and p["room_id"] == room and p["name"] == new
    s, p = call("GET", "/api/rooms", None, alice)
    assert [r["name"] for r in items(p, "rooms") if r["room_id"] == room] == [new]
    s, a = call("GET", "/api/availability?date=%s&start=09:00&end=10:00" % d, None, alice)
    assert [r["name"] for r in a["reserved"] if r["room_id"] == room] == [new]
    rows = mine(alice, room)
    assert len(rows) == 1 and rows[0]["room_name"] == new


def test_rename_refusals_API_007(admin, alice):
    room, name = new_room(admin)
    path = "/api/admin/rooms/%s" % room
    assert call("PATCH", path, {"name": "X"}, None)[0] == 401
    assert call("PATCH", path, {"name": "X"}, alice)[0] == 403
    assert call("PATCH", "/api/admin/rooms/%s" % NOROOM, {"name": "X"}, admin)[0] == 404
    for body in ({}, {"name": ""}, {"name": "  "}):
        s, p = call("PATCH", path, body, admin)
        assert s == 400 and refused(p)
    s, p = call("GET", "/api/rooms", None, alice)
    assert [r["name"] for r in items(p, "rooms") if r["room_id"] == room] == [name]


def test_room_maintenance_needs_administrator_RUL_010(admin, alice):
    room, name = new_room(admin)
    assert call("PATCH", "/api/admin/rooms/%s" % room, {"name": "Z"}, alice)[0] == 403
    assert retire(alice, room)[0] == 403
    assert retire(None, room)[0] == 401
    s, p = call("GET", "/api/rooms", None, alice)
    assert [r["name"] for r in items(p, "rooms") if r["room_id"] == room] == [name]


def test_retire_confirms_and_checks_order_API_008(admin, alice):
    room, name = new_room(admin)
    s, p = retire(admin, room)
    assert s == 200 and p["room_id"] == room and p["status"] == "retired"
    assert retire(admin, NOROOM)[0] == 404
    assert retire(alice, NOROOM)[0] == 403
    assert retire(None, NOROOM)[0] == 401


def test_retire_keeps_history_and_row_RUL_009(admin, alice):
    room, _ = new_room(admin)
    d = day()
    s, p = reserve(alice, room, d, "10:00", "11:00")
    assert s == 201
    assert retire(admin, room)[0] == 200
    rows = mine(alice, room)
    assert [r["reservation_id"] for r in rows] == [p["reservation_id"]]
    s, c = call("PATCH", "/api/admin/rooms/%s" % room, {"name": "Renamed-" + uuid.uuid4().hex[:6]}, admin)
    assert s == 200 and c["room_id"] == room
```

Block 2: tests for API-003, API-004, API-005 and the rules RUL-001 to RUL-008, RUL-011, RUL-012, RUL-014, RUL-015, RUL-016, RUL-018. It continues the same file and uses the helpers of Block 1.

```python
def test_confirms_reservation_with_details_RUL_014(admin, alice):
    room, name = new_room(admin)
    d = day()
    s, p = reserve(alice, room, d, "08:00", "09:00")
    assert s == 201, p
    assert p["reservation_id"] is not None and p["room_id"] == room
    assert p["room_name"] == name and p["date"] == d
    assert p["start_time"][:5] == "08:00" and p["end_time"][:5] == "09:00"


def test_accepts_edges_of_office_hours_RUL_006(admin, alice):
    room, _ = new_room(admin)
    d = day()
    assert reserve(alice, room, d, "08:00", "09:00")[0] == 201
    assert reserve(alice, room, d, "17:00", "18:00")[0] == 201


@pytest.mark.parametrize("start,end", [
    ("07:00", "08:30"), ("07:00", "07:30"), ("17:30", "18:30"), ("18:00", "19:00"), ("07:00", "19:00"),
])
def test_refuses_outside_office_hours_RUL_004(admin, alice, start, end):
    room, _ = new_room(admin)
    s, p = reserve(alice, room, day(), start, end)
    assert s == 422 and refused(p)
    assert "hour" in p["reason"].lower()


@pytest.mark.parametrize("offset", [5, 6])
def test_refuses_weekend_RUL_005(admin, alice, offset):
    room, _ = new_room(admin)
    s, p = reserve(alice, room, day(offset), "10:00", "11:00")
    assert s == 422 and refused(p)


def test_nothing_written_when_hours_refuse_RUL_007(admin, alice):
    room, _ = new_room(admin)
    d = day()
    assert reserve(alice, room, d, "06:00", "07:00")[0] == 422
    assert reserve(alice, room, day(5), "10:00", "11:00")[0] == 422
    assert mine(alice, room) == []
    assert state(alice, room, d, "06:00", "07:00") == (True, False)


def test_refuses_same_slot_twice_RUL_001(admin, alice, bob):
    room, _ = new_room(admin)
    d = day()
    assert reserve(alice, room, d, "10:00", "11:00")[0] == 201
    s, p = reserve(bob, room, d, "10:00", "11:00")
    assert s == 409 and refused(p)
    assert "booked" in p["reason"].lower()


def test_refuses_partial_overlap_RUL_001(admin, alice, bob):
    room, _ = new_room(admin)
    d = day()
    assert reserve(alice, room, d, "10:00", "12:00")[0] == 201
    for start, end in (("11:00", "13:00"), ("09:00", "10:30"), ("10:30", "11:30")):
        assert reserve(bob, room, d, start, end)[0] == 409


def test_accepts_touching_slot_and_other_room_RUL_001(admin, alice, bob):
    a, _ = new_room(admin)
    b, _ = new_room(admin)
    d = day()
    assert reserve(alice, a, d, "10:00", "11:00")[0] == 201
    assert reserve(bob, a, d, "11:00", "12:00")[0] == 201
    assert reserve(bob, b, d, "10:00", "11:00")[0] == 201


def test_simultaneous_requests_one_wins_RUL_002(admin, alice, bob):
    room, _ = new_room(admin)
    d = day()
    n = 8
    gate = threading.Barrier(n)

    def attempt(i):
        gate.wait()
        return reserve(alice if i % 2 == 0 else bob, room, d, "14:00", "15:00")[0]

    with ThreadPoolExecutor(max_workers=n) as pool:
        codes = list(pool.map(attempt, range(n)))
    assert codes.count(201) == 1, codes
    assert all(c == 409 for c in codes if c != 201), codes
    assert len(mine(alice, room)) + len(mine(bob, room)) == 1


def test_refusal_changes_nothing_RUL_003(admin, alice, bob):
    room, _ = new_room(admin)
    d = day()
    assert reserve(alice, room, d, "10:00", "11:00")[0] == 201
    before_a, before_b = mine(alice), mine(bob)
    assert reserve(bob, room, d, "10:00", "11:00")[0] == 409
    assert reserve(bob, room, d, "05:00", "06:00")[0] == 422
    assert reserve(bob, NOROOM, d, "10:00", "11:00")[0] == 404
    assert mine(alice) == before_a and mine(bob) == before_b


def test_refuses_retired_room_RUL_008(admin, alice):
    room, _ = new_room(admin)
    assert retire(admin, room)[0] == 200
    s, p = reserve(alice, room, day(), "10:00", "11:00")
    assert s == 422 and refused(p)
    assert "retired" in p["reason"].lower()


def test_unknown_room_is_404_API_003(alice):
    s, p = reserve(alice, NOROOM, day(), "10:00", "11:00")
    assert s == 404 and refused(p)


@pytest.mark.parametrize("body", [
    {"date": "2030-01-07", "start_time": "10:00", "end_time": "11:00"},
    {"room_id": 1, "date": "garbage", "start_time": "10:00", "end_time": "11:00"},
    {"room_id": 1, "date": "2030-01-07", "start_time": "10:00"},
    {"room_id": 1, "date": "2030-01-07", "start_time": "11:00", "end_time": "10:00"},
    {"room_id": 1, "date": "2030-01-07", "start_time": "11:00", "end_time": "11:00"},
])
def test_rejects_malformed_input_API_003(alice, body):
    s, p = call("POST", "/api/reservations", body, alice)
    assert s == 400 and refused(p)


def test_unidentified_request_is_401_API_003(admin, alice):
    room, _ = new_room(admin)
    d = day()
    s, p = reserve(None, room, d, "10:00", "11:00")
    assert s == 401 and refused(p)
    assert state(alice, room, d, "10:00", "11:00") == (True, False)


def test_requester_comes_from_identity_RUL_011(admin, alice, bob):
    room, _ = new_room(admin)
    s, p = reserve(alice, room, day(), "10:00", "11:00",
                   extra={"requester_id": "someone-else", "requester": "someone-else"})
    assert s == 201, p
    assert len(mine(alice, room)) == 1
    assert mine(bob, room) == []


def test_refusals_state_a_reason_RUL_015(admin, alice, bob):
    room, _ = new_room(admin)
    d = day()
    assert reserve(alice, room, d, "10:00", "11:00")[0] == 201
    for s, p in (reserve(bob, room, d, "10:00", "11:00"),
                 reserve(bob, room, d, "19:00", "20:00"),
                 reserve(bob, room, day(6), "10:00", "11:00")):
        assert s in (409, 422) and refused(p)


def test_answers_at_once_nothing_pending_RUL_018(admin, alice):
    room, _ = new_room(admin)
    s, p = reserve(alice, room, day(), "10:00", "11:00")
    assert s == 201
    assert "pending" not in json.dumps(p).lower()
    assert len(mine(alice, room)) == 1


def test_cancels_active_reservation_API_004(admin, alice):
    room, _ = new_room(admin)
    s, p = reserve(alice, room, day(), "10:00", "11:00")
    assert s == 201
    s, c = call("DELETE", "/api/reservations/%s" % p["reservation_id"], None, alice)
    assert s == 200, c
    assert str(c.get("reservation_id")) == str(p["reservation_id"])
    assert mine(alice, room) == []


def test_cancelling_twice_or_unknown_is_404_API_004(admin, alice):
    room, _ = new_room(admin)
    s, p = reserve(alice, room, day(), "10:00", "11:00")
    path = "/api/reservations/%s" % p["reservation_id"]
    assert call("DELETE", path, None, alice)[0] == 200
    s, c = call("DELETE", path, None, alice)
    assert s == 404 and refused(c)
    s, c = call("DELETE", "/api/reservations/%s" % NOROOM, None, alice)
    assert s == 404 and refused(c)


def test_cancel_unidentified_is_401_API_004(admin, alice):
    room, _ = new_room(admin)
    s, p = reserve(alice, room, day(), "10:00", "11:00")
    s, c = call("DELETE", "/api/reservations/%s" % p["reservation_id"], None, None)
    assert s == 401 and refused(c)
    assert len(mine(alice, room)) == 1


def test_cancel_path_must_be_a_number_API_004(alice):
    s, p = call("DELETE", "/api/reservations/not-a-number", None, alice)
    assert s == 400 and refused(p)


def test_slot_reusable_after_cancel_RUL_012(admin, alice, bob):
    room, _ = new_room(admin)
    d = day()
    s, p = reserve(alice, room, d, "15:00", "16:00")
    assert reserve(bob, room, d, "15:00", "16:00")[0] == 409
    assert call("DELETE", "/api/reservations/%s" % p["reservation_id"], None, alice)[0] == 200
    assert state(bob, room, d, "15:00", "16:00") == (True, False)
    assert reserve(bob, room, d, "15:00", "16:00")[0] == 201


def test_lists_only_own_reservations_RUL_016(admin, alice, bob):
    room, _ = new_room(admin)
    d = day()
    assert reserve(alice, room, d, "09:00", "10:00")[0] == 201
    assert reserve(bob, room, d, "10:00", "11:00")[0] == 201
    a, b = mine(alice, room), mine(bob, room)
    assert len(a) == 1 and a[0]["start_time"][:5] == "09:00"
    assert len(b) == 1 and b[0]["start_time"][:5] == "10:00"
    s, p = call("GET", "/api/reservations/mine?requester_id=other", None, bob)
    assert s == 200
    assert all(r["room_id"] != room or r["start_time"][:5] == "10:00" for r in items(p, "reservations"))


def test_mine_is_empty_list_not_error_API_005(admin, alice):
    s, p = call("GET", "/api/reservations/mine", None, alice)
    assert s == 200
    assert isinstance(items(p, "reservations"), list)


def test_mine_unidentified_is_401_API_005():
    s, p = call("GET", "/api/reservations/mine", None, None)
    assert s == 401 and refused(p)


def test_mine_fields_and_order_API_005(admin, alice):
    room, name = new_room(admin)
    d = day()
    assert reserve(alice, room, d, "11:00", "12:00")[0] == 201
    assert reserve(alice, room, d, "09:00", "10:00")[0] == 201
    rows = mine(alice, room)
    assert [r["start_time"][:5] for r in rows] == ["09:00", "11:00"]
    for r in rows:
        assert r["room_name"] == name and r["reservation_id"] is not None
        assert r["end_time"] and (r.get("reservation_date") or r.get("date")) == d
```

## Do not
- Do not make the tests depend on file names, function names, the database product or the framework; use HTTP only.
- Do not use any library other than pytest and the Python standard library.
- Do not decide who may cancel a reservation, the slot length, the four-hour limit, public holidays, the time zone or the sign-in method; ask the person. No test checks them.
- Do not test whether availability may be viewed without signing in, or how the floor field of HFS-004 is handled; the design does not settle them.
- Do not test the look or layout of any screen.
- Do not hard-code secrets or real credentials; the identity headers come from the environment.
- Do not delete data directly in the store to clean up; each test uses its own new room.

## Traceability
Derives from: API-001, API-002, API-003, API-004, API-005, API-006, API-007, API-008; RUL-001, RUL-002, RUL-003, RUL-004, RUL-005, RUL-006, RUL-007, RUL-008, RUL-009, RUL-010, RUL-011, RUL-012, RUL-013, RUL-014, RUL-015, RUL-016, RUL-017, RUL-018; UC-001, UC-002, UC-003, UC-004, UC-005, UC-006, UC-007; TBL-001, TBL-002; and the files 00-foundation.md and UC-001 to UC-007 whose "Done when" lists these tests prove.
