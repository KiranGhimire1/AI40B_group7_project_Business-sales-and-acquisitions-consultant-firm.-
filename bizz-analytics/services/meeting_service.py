"""US-16 Calendar: meeting rules and database access (kept out of the routes)."""
from datetime import datetime, timezone

from database.db import query_all

STATUSES = ("scheduled", "rescheduled", "cancelled")


class MeetingError(ValueError):
    """A problem with the data the user sent. The message is safe to show on screen."""


# ---------------------------------------------------------------- date helpers
def parse_dt(value):
    """Turn an ISO-8601 string (e.g. from JavaScript's toISOString) into an aware UTC datetime."""
    if not isinstance(value, str) or not value.strip():
        raise MeetingError("A valid date and time is required.")
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        raise MeetingError("That date and time is not valid.") from None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def fmt_dt(dt):
    """One fixed text format in the database, so plain string comparison sorts correctly."""
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def to_dict(row, viewer_id=None):
    """A database row as the JSON the browser receives."""
    return {
        "id": row["id"],
        "title": row["title"],
        "description": row["description"],
        "attendee_email": row["attendee_email"],
        "start_at": row["start_at"],
        "end_at": row["end_at"],
        "status": row["status"],
    }
    


# ---------------------------------------------------------------- reading
def list_meetings(user, start=None, end=None):
    """Meetings that overlap [start, end), soonest first."""
    sql = "SELECT * FROM meetings WHERE "
    args = []
    sql += "owner_id = ?"
    args.append(user["id"])
    if start:
        sql += " AND end_at > ?"
        args.append(fmt_dt(parse_dt(start)))
    if end:
        sql += " AND start_at < ?"
        args.append(fmt_dt(parse_dt(end)))
    sql += " ORDER BY start_at, id"
    return [to_dict(row, user["id"]) for row in query_all(sql, args)]