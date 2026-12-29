from datetime import datetime, timedelta, timezone

NEPAL = timezone(timedelta(hours=5, minutes=45))  # Nepal has no summer time


def nepal_now():
    """The time on a clock in Nepal, wherever the server is."""
    return datetime.now(NEPAL).replace(tzinfo=None, microsecond=0)
