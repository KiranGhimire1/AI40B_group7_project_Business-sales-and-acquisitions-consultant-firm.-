
"""Consultant model for US-17: Consultant Profiles."""

from app.database.db import query_one, query_all


class Consultant:
    """Database operations for consultant profiles."""

    @staticmethod
    def get_all(specialization=None, industry=None, search=None):
        """Return consultants with optional filters and keyword search."""

        sql = """
            SELECT
                id,
                name,
                company,
                location,
                industry,
                specialization,
                experience_years,
                availability,
                bio,
                avatar
            FROM users
            WHERE role = 'consultant'
        """
        params = []

        if specialization:
            sql += " AND specialization = ?"
            params.append(specialization)

        if industry:
            sql += " AND industry = ?"
            params.append(industry)

        if search:
            keyword = f"%{search}%"
            sql += """
                AND (
                    LOWER(name) LIKE LOWER(?)
                    OR LOWER(specialization) LIKE LOWER(?)
                    OR LOWER(industry) LIKE LOWER(?)
                )
            """
            params.extend([keyword, keyword, keyword])

        sql += " ORDER BY name COLLATE NOCASE"

        return query_all(sql, tuple(params))

    @staticmethod
    def get_by_id(consultant_id):
        """Return one consultant profile by ID."""

        return query_one(
            """
            SELECT
                id,
                name,
                company,
                location,
                industry,
                specialization,
                experience_years,
                availability,
                bio,
                avatar
            FROM users
            WHERE id = ? AND role = 'consultant'
            """,
            (consultant_id,),
        )

    @staticmethod
    def get_specializations():
        """Return distinct specializations used by consultants."""

        rows = query_all(
            """
            SELECT DISTINCT specialization
            FROM users
            WHERE role = 'consultant'
              AND specialization IS NOT NULL
              AND TRIM(specialization) != ''
            ORDER BY specialization COLLATE NOCASE
            """
        )

        return [row["specialization"] for row in rows]
