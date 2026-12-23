from app.models.listing import Listing


class ListingController:
    """Coordinates marketplace listing activity."""

    @staticmethod
    def get_all():
        return Listing.get_public_listings()

    @staticmethod
    def get_detail(listing_id, viewer_id):
        listing = Listing.get_public_by_id(listing_id)

        if listing is None:
            return None

        # Record a genuine view while excluding the listing owner.
        Listing.record_view(listing_id, viewer_id)

        return listing

    @staticmethod
    def submit_inquiry(user, listing_id, message):
        if user["role"] != "buyer":
            return False, "Only buyers can submit listing inquiries."

        try:
            Listing.create_inquiry(
                listing_id,
                user["id"],
                message
            )
        except ValueError as exc:
            return False, str(exc)

        return True, "Your inquiry was submitted successfully."