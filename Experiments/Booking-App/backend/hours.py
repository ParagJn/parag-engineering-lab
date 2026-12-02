from datetime import date as Date
from .settings import OPEN_TIME, CLOSE_TIME, WEEKEND_DAYS


def check_hours(date_str: str, start: str, end: str) -> tuple[bool, str]:
    """Return (ok, reason). reason is empty when ok is True."""
    try:
        d = Date.fromisoformat(date_str)
    except ValueError:
        return False, "Invalid date."

    if d.weekday() in WEEKEND_DAYS:
        return False, "Bookings are accepted only on weekdays (Monday to Friday)."

    if start < OPEN_TIME or end > CLOSE_TIME:
        return (
            False,
            f"Bookings are accepted only during office hours "
            f"({OPEN_TIME} to {CLOSE_TIME} on weekdays).",
        )

    return True, ""
