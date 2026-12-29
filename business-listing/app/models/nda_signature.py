from app.models.record import Record


class NdaSignature(Record):
    """A signed confidentiality agreement for one listing. It cannot be changed or taken back."""

    TABLE = "nda_signatures"
    VERSION = 1  # raise this when TERMS change, so it stays clear which text somebody signed
    TERMS = (
        ("What is confidential", "Everything the seller shows you about this business that is not public: its accounts, "
                                 "customers, suppliers, staff, contracts and plans."),
        ("What you may do with it", "Use it only to decide whether to buy this business. You may show it to your lawyer, "
                                    "accountant or bank when they agree to the same rules."),
        ("What you may not do", "Do not publish it, pass it on, or use it to compete with the business. Do not contact "
                                "its staff, customers or suppliers about the sale without the seller’s permission."),
        ("If you do not buy", "Delete the files and return or destroy any copies when the seller asks for it."),
        ("How long this lasts", "Two years from the day you sign, even if the talks end earlier."),
    )
    SELECT = ("SELECT n.*, l.title, l.seller_id, u.full_name, u.company, s.full_name AS seller_name "
              "FROM nda_signatures n JOIN listings l ON l.id = n.listing_id "
              "JOIN users u ON u.id = n.user_id JOIN users s ON s.id = l.seller_id ")

    @classmethod
    def for_listing_and_user(cls, listing_id, user_id):
        return cls._one(cls.SELECT + "WHERE n.listing_id = %s AND n.user_id = %s", (listing_id, user_id))

    @classmethod
    def signed_by(cls, user_id):
        return cls._all(cls.SELECT + "WHERE n.user_id = %s ORDER BY n.id DESC", (user_id,))

    @classmethod
    def received_by(cls, seller_id):
        """Signatures of buyers, on all listings of one seller."""
        return cls._all(cls.SELECT + "WHERE l.seller_id = %s ORDER BY n.id DESC", (seller_id,))

    @classmethod
    def sign(cls, listing_id, user_id, signature, ip_address):
        """Returns False when this person had signed already. The first signature stays."""
        _, rows = cls._db().execute(
            "INSERT IGNORE INTO nda_signatures (listing_id, user_id, signature, version, ip_address) "
            "VALUES (%s, %s, %s, %s, %s)", (listing_id, user_id, signature, cls.VERSION, ip_address))
        return rows == 1
