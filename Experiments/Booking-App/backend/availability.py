import re
from datetime import date as Date
from typing import Optional

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from .db import get_connection
from .rooms import list_bookable_rooms

router = APIRouter()

_TIME_RE = re.compile(r"^\d{2}:\d{2}$")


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


# ── API-002 GET /api/availability ─────────────────────────────────────────────

@router.get("/availability")
def api_availability(
    request: Request,
    date: Optional[str] = None,
    start: Optional[str] = None,
    end: Optional[str] = None,
):
    if not _valid_date(date):
        return _refusal("date is required and must be YYYY-MM-DD.", 400)
    if not _valid_time(start):
        return _refusal("start is required and must be HH:MM.", 400)
    if not _valid_time(end):
        return _refusal("end is required and must be HH:MM.", 400)
    if end <= start:
        return _refusal("end must be later than start.", 400)

    bookable = list_bookable_rooms()
    if not bookable:
        return {"free": [], "reserved": []}

    bookable_ids = {r["room_id"] for r in bookable}

    conn = get_connection()
    try:
        rows = conn.execute(
            """SELECT DISTINCT room_id FROM reservations
               WHERE reservation_date = ?
                 AND status           = 'active'
                 AND start_time       < ?
                 AND ?                < end_time""",
            (date, end, start),
        ).fetchall()
    finally:
        conn.close()

    reserved_ids = {r["room_id"] for r in rows} & bookable_ids
    name_map = {r["room_id"]: r["name"] for r in bookable}

    free = [
        {"room_id": rid, "name": name_map[rid]}
        for rid in bookable_ids
        if rid not in reserved_ids
    ]
    reserved = [
        {"room_id": rid, "name": name_map[rid]}
        for rid in reserved_ids
    ]

    return {"free": free, "reserved": reserved}
