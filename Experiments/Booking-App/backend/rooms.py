from typing import Optional

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .db import get_connection
from .identity import get_requester, is_admin

router = APIRouter()


class NameBody(BaseModel):
    name: Optional[str] = None


def _refusal(reason: str, status: int) -> JSONResponse:
    return JSONResponse({"refused": True, "reason": reason}, status_code=status)


# ── Shared helpers used by other modules ──────────────────────────────────────

def get_room(room_id: int) -> Optional[dict]:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT room_id, name, status FROM rooms WHERE room_id = ?", (room_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def list_bookable_rooms() -> list[dict]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT room_id, name FROM rooms WHERE status = 'bookable' ORDER BY room_id"
        ).fetchall()
        return [{"room_id": r["room_id"], "name": r["name"]} for r in rows]
    finally:
        conn.close()


# ── API-001 GET /api/rooms ────────────────────────────────────────────────────

@router.get("/rooms")
def api_get_rooms():
    try:
        return {"rooms": list_bookable_rooms()}
    except Exception:
        return _refusal("Could not retrieve rooms.", 500)


# ── API-006 POST /api/admin/rooms ─────────────────────────────────────────────

@router.post("/admin/rooms", status_code=201)
def api_add_room(request: Request, body: NameBody):
    requester = get_requester(request)
    if requester == "not identified":
        return _refusal("Requester not identified.", 401)
    if not is_admin(request):
        return _refusal("Administrator role required.", 403)

    name = (body.name or "").strip()
    if not name:
        return _refusal("Room name is required and must not be empty.", 400)

    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO rooms (name) VALUES (?)", (name,))
        conn.commit()
        return JSONResponse({"room_id": cur.lastrowid, "name": name}, status_code=201)
    finally:
        conn.close()


# ── API-007 PATCH /api/admin/rooms/{room_id} ──────────────────────────────────

@router.patch("/admin/rooms/{room_id}")
def api_rename_room(room_id: str, request: Request, body: NameBody):
    requester = get_requester(request)
    if requester == "not identified":
        return _refusal("Requester not identified.", 401)
    if not is_admin(request):
        return _refusal("Administrator role required.", 403)

    try:
        rid = int(room_id)
    except (ValueError, TypeError):
        return _refusal("Room identifier must be a whole number.", 400)

    conn = get_connection()
    try:
        row = conn.execute("SELECT room_id FROM rooms WHERE room_id = ?", (rid,)).fetchone()
        if not row:
            return _refusal("Room does not exist.", 404)

        name = (body.name or "").strip()
        if not name:
            return _refusal("Room name is required and must not be empty.", 400)

        conn.execute("UPDATE rooms SET name = ? WHERE room_id = ?", (name, rid))
        conn.commit()
        return {"room_id": rid, "name": name}
    finally:
        conn.close()


# ── API-008 POST /api/admin/rooms/{room_id}/retire ────────────────────────────

@router.post("/admin/rooms/{room_id}/retire")
def api_retire_room(room_id: str, request: Request):
    requester = get_requester(request)
    if requester == "not identified":
        return _refusal("Requester not identified.", 401)
    if not is_admin(request):
        return _refusal("Administrator role required.", 403)

    try:
        rid = int(room_id)
    except (ValueError, TypeError):
        return _refusal("Room identifier must be a whole number.", 400)

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT room_id, name FROM rooms WHERE room_id = ?", (rid,)
        ).fetchone()
        if not row:
            return _refusal("Room does not exist.", 404)

        conn.execute("UPDATE rooms SET status = 'retired' WHERE room_id = ?", (rid,))
        conn.commit()
        return {"room_id": rid, "name": row["name"], "status": "retired"}
    finally:
        conn.close()
