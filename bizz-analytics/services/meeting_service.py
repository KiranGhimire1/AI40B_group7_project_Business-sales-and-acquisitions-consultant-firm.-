"""US-16 Calendar: meeting rules and database access (kept out of the routes)."""
from datetime import datetime, timezone

from database.db import execute, insert, now_iso, query_all, query_one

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


def get_owned(meeting_id, owner_id):
    return query_one("SELECT * FROM meetings WHERE id = ? AND owner_id = ?", (meeting_id, owner_id))

def parse_range(data):
    start, end = parse_dt(data.get("start_at")), parse_dt(data.get("end_at"))
    if end <= start:
        raise MeetingError("The meeting must end after it starts.")
    return start, end


# ---------------------------------------------------------------- writing
def _reload(meeting_id, owner_id):
    return to_dict(query_one("SELECT * FROM meetings WHERE id = ?", (meeting_id,)), owner_id)


def create_meeting(owner_id, fields):
    ts = now_iso()
    new_id = insert(
        """INSERT INTO meetings (owner_id, title, description, attendee_email,
                                 start_at, end_at, status, created_at, updated_at)
           VALUES (?,?,?,?,?,?, 'scheduled', ?, ?)""",
        (owner_id, fields["title"], fields["description"], fields["attendee_email"],
         fmt_dt(fields["start_at"]), fmt_dt(fields["end_at"]), ts, ts))
    return _reload(new_id, owner_id)




def reschedule_meeting(meeting_id, owner_id, start, end):
    execute("""UPDATE meetings SET start_at = ?, end_at = ?, status = 'rescheduled', updated_at = ?
               WHERE id = ? AND owner_id = ?""",
            (fmt_dt(start), fmt_dt(end), now_iso(), meeting_id, owner_id))
    return _reload(meeting_id, owner_id)




def cancel_meeting(meeting_id, owner_id):
    execute("UPDATE meetings SET status = 'cancelled', updated_at = ? WHERE id = ? AND owner_id = ?",
            (now_iso(), meeting_id, owner_id))
    return _reload(meeting_id, owner_id)