import re
import sqlite3
from datetime import date as Date
from typing import Optional

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .db import get_connection, _DB_PATH
from .identity import get_requester
from .hours import check_hours
from .rooms import get_room

router = APIRouter()

_TIME_RE = re.compile(r"^\d{2}:\d{2}$")


class ReservationBody(BaseModel):
    room_id: Optional[int] = None
    date: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None


class OverlapError(Exception):
    pass


def _refusal(reason: str, status: int) -> JSONResponse:
    return JSONResponse({"refused": True, "reason": reason}, status_code=status)


def _valid_date(s: Optional[str]) -> bool:
    if not s:
        return False
    try:
        Date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _valid_time(s: Optional[str]) -> bool:
    return bool(s and _TIME_RE.match(s))


def _insert_reservation(
    room_id: int, requester_id: str, date: str, start_time: str, end_time: str
) -> int:
    """Insert a reservation using BEGIN IMMEDIATE to serialise concurrent writes."""
    conn = sqlite3.connect(str(_DB_PATH), check_same_thread=False, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        conn.execute("BEGIN IMMEDIATE")
        overlap = conn.execute(
            """SELECT 1 FROM reservations
               WHERE room_id          = ?
                 AND reservation_date = ?
                 AND status           = 'active'
                 AND start_time       < ?
                 AND ?                < end_time
               LIMIT 1""",
            (room_id, date, end_time, start_time),
        ).fetchone()
        if overlap:
            conn.execute("ROLLBACK")
            raise OverlapError("The room is already booked for this time slot.")
        cur = conn.execute(
            """INSERT INTO reservations
               (room_id, requester_id, reservation_date, start_time, end_time)
               VALUES (?, ?, ?, ?, ?)""",
            (room_id, requester_id, date, start_time, end_time),
        )
        conn.execute("COMMIT")
        return cur.lastrowid
    except OverlapError:
        raise
    except Exception:
        try:
            conn.execute("ROLLBACK")
        except Exception:
            pass
        raise
    finally:
        conn.close()


# ── API-003 POST /api/reservations ───────────────────────────────────────────

@router.post("/reservations", status_code=201)
def api_reserve(request: Request, body: ReservationBody):
    # 1. Input validation (400)
    if body.room_id is None:
        return _refusal("room_id is required.", 400)
    if not _valid_date(body.date):
        return _refusal("date is required and must be YYYY-MM-DD.", 400)
    if not _valid_time(body.start_time):
        return _refusal("start_time is required and must be HH:MM.", 400)
    if not _valid_time(body.end_time):
        return _refusal("end_time is required and must be HH:MM.", 400)
    if body.end_time <= body.start_time:
        return _refusal("end_time must be later than start_time.", 400)

    # 2. Identity (401)
    requester = get_requester(request)
    if requester == "not identified":
        return _refusal("Requester not identified.", 401)

    # 3. Room existence and status (404 / 422)
    room = get_room(body.room_id)
    if room is None:
        return _refusal("Room does not exist.", 404)
    if room["status"] == "retired":
        return _refusal("The room is retired and cannot be reserved.", 422)

    # 4. Office-hours check (422)
    ok, reason = check_hours(body.date, body.start_time, body.end_time)
    if not ok:
        return _refusal(reason, 422)

    # 5. Write (409 on overlap)
    try:
        rid = _insert_reservation(
            body.room_id, requester, body.date, body.start_time, body.end_time
        )
    except OverlapError as e:
        return _refusal(str(e), 409)

    return JSONResponse(
        {
            "reservation_id": rid,
            "room_id": body.room_id,
            "room_name": room["name"],
            "date": body.date,
            "start_time": body.start_time,
            "end_time": body.end_time,
        },
        status_code=201,
    )


# ── API-004 DELETE /api/reservations/{reservation_id} ────────────────────────

@router.delete("/reservations/{reservation_id}")
def api_cancel(reservation_id: str, request: Request):
    # Identity first
    requester = get_requester(request)
    if requester == "not identified":
        return _refusal("Requester not identified.", 401)

    try:
        rid = int(reservation_id)
    except (ValueError, TypeError):
        return _refusal("Reservation identifier must be a whole number.", 400)

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT reservation_id, status FROM reservations WHERE reservation_id = ?",
            (rid,),
        ).fetchone()
        if row is None or row["status"] == "cancelled":
            return _refusal("Reservation does not exist or is already cancelled.", 404)

        conn.execute(
            "UPDATE reservations SET status = 'cancelled' WHERE reservation_id = ?",
            (rid,),
        )
        conn.commit()
        return {"cancelled": True, "reservation_id": rid}
    finally:
        conn.close()


# ── API-005 GET /api/reservations/mine ───────────────────────────────────────

@router.get("/reservations/mine")
def api_my_reservations(request: Request):
    requester = get_requester(request)
    if requester == "not identified":
        return _refusal("Requester not identified.", 401)

    conn = get_connection()
    try:
        rows = conn.execute(
            """SELECT r.reservation_id,
                      r.room_id,
                      rm.name        AS room_name,
                      r.reservation_date,
                      r.start_time,
                      r.end_time
               FROM reservations r
               JOIN rooms rm ON r.room_id = rm.room_id
               WHERE r.requester_id = ?
                 AND r.status        = 'active'
               ORDER BY r.reservation_date, r.start_time""",
            (requester,),
        ).fetchall()
        return {
            "reservations": [
                {
                    "reservation_id": r["reservation_id"],
                    "room_id": r["room_id"],
                    "room_name": r["room_name"],
                    "reservation_date": r["reservation_date"],
                    "start_time": r["start_time"],
                    "end_time": r["end_time"],
                }
                for r in rows
            ]
        }
    finally:
        conn.close()
