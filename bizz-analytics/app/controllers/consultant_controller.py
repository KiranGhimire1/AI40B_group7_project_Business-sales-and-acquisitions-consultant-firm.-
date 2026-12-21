
"""Controller for US-17: Consultant Profiles."""

from app.models.consultant import Consultant
from app.utils.validators import INDUSTRIES


def get_consultant_directory(
    specialization=None,
    industry=None,
    search=None,
):
    """Prepare consultant directory data and filter options."""

    specialization = (
        specialization.strip() if isinstance(specialization, str) else None
    )
    industry = industry.strip() if isinstance(industry, str) else None
    search = search.strip() if isinstance(search, str) else None

    consultants = Consultant.get_all(
        specialization=specialization,
        industry=industry,
        search=search,
    )

    specializations = Consultant.get_specializations()

    return {
        "consultants": consultants,
        "specializations": specializations,
        "industries": INDUSTRIES,
        "selected_specialization": specialization or "",
        "selected_industry": industry or "",
        "search_query": search or "",
    }


def get_consultant_profile(consultant_id):
    """Retrieve a consultant profile."""

    return Consultant.get_by_id(consultant_id)
