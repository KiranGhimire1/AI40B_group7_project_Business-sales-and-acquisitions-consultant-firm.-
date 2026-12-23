from datetime import date, datetime, timedelta, timezone

from app.database.db import query_all, query_one


class Analytics:
    """Aggregates genuine listing activity for US-19."""

    @staticmethod
    def _parse_date(value, label):
        if value in (None, ""):
            return None

        if not isinstance(value, str):
            raise ValueError(f"Invalid {label}.")

        try:
            parsed = date.fromisoformat(value)
        except ValueError:
            raise ValueError(f"Invalid {label}. Use YYYY-MM-DD.")

        if parsed.isoformat() != value:
            raise ValueError(f"Invalid {label}. Use YYYY-MM-DD.")

        return parsed

    @staticmethod
    def _positive_id(value, label):
        if value in (None, ""):
            return None

        try:
            result = int(value)
        except (TypeError, ValueError):
            raise ValueError(f"Invalid {label}.")

        if result < 1 or str(result) != str(value).strip():
            raise ValueError(f"Invalid {label}.")

        return result

    @classmethod
    def _filters(cls, filters):
        filters = filters or {}

        today = datetime.now(timezone.utc).date()

        end_date = cls._parse_date(
            filters.get("end_date"), "end date"
        ) or today

        start_date = cls._parse_date(
            filters.get("start_date"), "start date"
        ) or (end_date - timedelta(days=29))

        if start_date > end_date:
            raise ValueError("Start date cannot be after end date.")

        listing_id = cls._positive_id(
            filters.get("listing_id"), "listing"
        )

        consultant_id = cls._positive_id(
            filters.get("consultant_id"), "consultant"
        )

        return {
            "start_date": start_date,
            "end_date": end_date,
            "end_exclusive": end_date + timedelta(days=1),
            "listing_id": listing_id,
            "consultant_id": consultant_id,
        }

    @staticmethod
    def _listing_scope(user, filters):
        """Build a listing scope based on the signed-in role."""

        user_id = user["id"]
        role = user["role"]

        if role == "seller":
            if filters["consultant_id"] is not None:
                raise ValueError(
                    "Sellers cannot filter analytics by consultant."
                )

            return "l.user_id = ?", [user_id]

        if role == "consultant":
            if (
                filters["consultant_id"] is not None
                and filters["consultant_id"] != user_id
            ):
                raise ValueError(
                    "Consultants can only view their own analytics."
                )

            return (
                "(l.consultant_id = ? OR "
                "(l.consultant_id IS NULL AND l.user_id = ?))",
                [user_id, user_id],
            )

        if role != "admin":
            raise ValueError(
                "Only sellers, consultants and administrators can view analytics."
            )

        consultant_id = filters["consultant_id"]

        if consultant_id is not None:
            consultant = query_one(
                "SELECT id FROM users WHERE id = ? AND role = 'consultant'",
                (consultant_id,),
            )

            if not consultant:
                raise ValueError("Selected consultant does not exist.")

            return (
                "(l.consultant_id = ? OR "
                "(l.consultant_id IS NULL AND l.user_id = ?))",
                [consultant_id, consultant_id],
            )

        return "1 = 1", []
    @staticmethod
    def _count_events(table, date_column, scope, scope_args, filters):
        conditions = [
            scope,
            f"e.{date_column} >= ?",
            f"e.{date_column} < ?",
        ]

        args = list(scope_args) + [
            filters["start_date"].isoformat(),
            filters["end_exclusive"].isoformat(),
        ]

        if filters["listing_id"] is not None:
            conditions.append("l.id = ?")
            args.append(filters["listing_id"])

        result = query_one(
            f"""
            SELECT COUNT(*) AS total
            FROM {table} e
            JOIN listings l ON l.id = e.listing_id
            WHERE {" AND ".join(conditions)}
            """,
            args,
        )

        return result["total"] if result else 0

    @staticmethod
    def _daily_events(
        table, date_column, scope, scope_args, filters
    ):
        conditions = [
            scope,
            f"e.{date_column} >= ?",
            f"e.{date_column} < ?",
        ]

        args = list(scope_args) + [
            filters["start_date"].isoformat(),
            filters["end_exclusive"].isoformat(),
        ]

        if filters["listing_id"] is not None:
            conditions.append("l.id = ?")
            args.append(filters["listing_id"])

        rows = query_all(
            f"""
            SELECT DATE(e.{date_column}) AS event_date,
                   COUNT(*) AS total
            FROM {table} e
            JOIN listings l ON l.id = e.listing_id
            WHERE {" AND ".join(conditions)}
            GROUP BY DATE(e.{date_column})
            ORDER BY event_date
            """,
            args,
        )

        return {
            str(row["event_date"]): row["total"]
            for row in rows
        }

    @classmethod
    def get_dashboard(cls, user, raw_filters=None):
        """Return filtered analytics using actual database events."""

        filters = cls._filters(raw_filters)

        scope, scope_args = cls._listing_scope(user, filters)

        listing_id = filters["listing_id"]

        if listing_id is not None:
            accessible = query_one(
                f"""
                SELECT l.id
                FROM listings l
                WHERE l.id = ? AND {scope}
                """,
                [listing_id, *scope_args],
            )

            if not accessible:
                raise ValueError("Selected listing is not available.")

        views = cls._count_events(
            "listing_views",
            "viewed_at",
            scope,
            scope_args,
            filters,
        )

        inquiries = cls._count_events(
            "listing_inquiries",
            "created_at",
            scope,
            scope_args,
            filters,
        )

        conversion_rate = (
            round(inquiries / views * 100, 2)
            if views > 0 else 0
        )

        view_days = cls._daily_events(
            "listing_views",
            "viewed_at",
            scope,
            scope_args,
            filters,
        )

        inquiry_days = cls._daily_events(
            "listing_inquiries",
            "created_at",
            scope,
            scope_args,
            filters,
        )

        trends = []
        current = filters["start_date"]

        while current <= filters["end_date"]:
            day = current.isoformat()
            day_views = view_days.get(day, 0)
            day_inquiries = inquiry_days.get(day, 0)

            trends.append({
                "date": day,
                "views": day_views,
                "inquiries": day_inquiries,
                "conversion_rate": (
                    round(day_inquiries / day_views * 100, 2)
                    if day_views > 0 else 0
                ),
            })

            current += timedelta(days=1)

        start = filters["start_date"].isoformat()
        end = filters["end_exclusive"].isoformat()

        listing_rows = query_all(
            f"""
            SELECT
                l.id,
                l.business_name,
                COALESCE(v.total, 0) AS views,
                COALESCE(i.total, 0) AS inquiries
            FROM listings l
            LEFT JOIN (
                SELECT listing_id, COUNT(*) AS total
                FROM listing_views
                WHERE viewed_at >= ? AND viewed_at < ?
                GROUP BY listing_id
            ) v ON v.listing_id = l.id
            LEFT JOIN (
                SELECT listing_id, COUNT(*) AS total
                FROM listing_inquiries
                WHERE created_at >= ? AND created_at < ?
                GROUP BY listing_id
            ) i ON i.listing_id = l.id
            WHERE {scope}
            {"AND l.id = ?" if listing_id is not None else ""}
            ORDER BY views DESC, inquiries DESC, l.id DESC
            """,
            [
                start, end, start, end,
                *scope_args,
                *([listing_id] if listing_id is not None else []),
            ],
        )

        listings = []

        for row in listing_rows:
            item = dict(row)
            item["conversion_rate"] = (
                round(item["inquiries"] / item["views"] * 100, 2)
                if item["views"] > 0 else 0
            )
            listings.append(item)

        available_listings = query_all(
            f"""
            SELECT l.id, l.business_name
            FROM listings l
            WHERE {scope}
            ORDER BY LOWER(l.business_name), l.id
            """,
            scope_args,
        )

        available_consultants = []

        if user["role"] == "admin":
            available_consultants = query_all(
                """
                SELECT id, name
                FROM users
                WHERE role = 'consultant'
                ORDER BY LOWER(name), id
                """
            )

        return {
            "summary": {
                "total_views": views,
                "total_inquiries": inquiries,
                "conversion_rate": conversion_rate,
            },
            "trends": trends,
            "listings": listings,
            "available_listings": [
                dict(row) for row in available_listings
            ],
            "available_consultants": [
                dict(row) for row in available_consultants
            ],
            "filters": {
                "start_date": start,
                "end_date": filters["end_date"].isoformat(),
                "listing_id": listing_id,
                "consultant_id": filters["consultant_id"],
            },
        }
