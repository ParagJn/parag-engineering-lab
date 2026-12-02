from fastapi import Request


def get_requester(request: Request) -> str:
    uid = request.headers.get("X-User-Id", "").strip()
    return uid if uid else "not identified"


def is_admin(request: Request) -> bool:
    return request.headers.get("X-Admin", "").strip().lower() == "true"
