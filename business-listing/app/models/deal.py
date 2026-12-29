from app.models.record import Record


class DealError(Exception):
    """A step that is not possible. The message can be shown to the person."""


class Deal(Record):
    """A buyer's offer for a listing. STEPS says who may move it where; nothing else changes its stage."""

    TABLE = "deals"
    PATH = {"offer": "Offer", "negotiation": "Negotiation", "diligence": "Due diligence", "agreement": "Agreement",
            "closed": "Closed"}
    STAGES = {**PATH, "declined": "Declined", "withdrawn": "Withdrawn"}
    CHECKING = ("diligence", "agreement")  # the checklist can be filled in
    OPEN = ("offer", "negotiation", "diligence", "agreement")
    # stage now: {next stage: (who may do it, words on the button)}
    STEPS = {
        "offer": {"negotiation": ("seller", "Accept and negotiate")},
        "negotiation": {"diligence": ("both", "Start due diligence")},
        "diligence": {"agreement": ("both", "Move to agreement")},
        "agreement": {"closed": ("seller", "Close the deal")},
    }
    NEWS = {"offer": "There is a new offer for your business", "negotiation": "Your offer was accepted for negotiation",
            "diligence": "Due diligence has started", "agreement": "Your deal moved to agreement",
            "closed": "Your deal is closed", "declined": "Your offer was declined",
            "withdrawn": "The buyer withdrew the offer"}
    SELECT = ("SELECT d.*, l.title, l.seller_id, l.asking_price, b.full_name AS buyer_name, s.full_name AS seller_name "
              "FROM deals d JOIN listings l ON l.id = d.listing_id "
              "JOIN users b ON b.id = d.buyer_id JOIN users s ON s.id = l.seller_id ")

    # ---------- reading ----------
    @property
    def stage_label(self):
        return self.STAGES[self.stage]

    @property
    def is_open(self):
        return self.stage in self.OPEN

    @property
    def has_checklist(self):
        return self.stage in (*self.CHECKING, "closed")

    def side_of(self, user_id):
        return {self.buyer_id: "buyer", self.seller_id: "seller"}.get(user_id)

    def other_id(self, user_id):
        return self.seller_id if user_id == self.buyer_id else self.buyer_id

    def steps_for(self, user_id):
        """What this person can do now: [(stage, words)]"""
        side = self.side_of(user_id)
        if side is None or not self.is_open:
            return []
        steps = [(stage, words) for stage, (who, words) in self.STEPS[self.stage].items() if who in (side, "both")]
        return steps + [("withdrawn", "Withdraw the offer") if side == "buyer" else ("declined", "Decline")]

    @classmethod
    def for_user(cls, user_id):
        return cls._all(cls.SELECT + "WHERE d.buyer_id = %s OR l.seller_id = %s ORDER BY d.updated_at DESC, d.id DESC",
                        (user_id, user_id))

    @classmethod
    def find_for(cls, deal_id, user_id):
        """None when the deal does not exist or this person is not in it."""
        return cls._one(cls.SELECT + "WHERE d.id = %s AND (d.buyer_id = %s OR l.seller_id = %s)",
                        (deal_id, user_id, user_id))

    @classmethod
    def open_for(cls, listing_id, buyer_id):
        return cls._one(cls.SELECT + "WHERE d.listing_id = %s AND d.buyer_id = %s AND d.stage IN "
                        "('offer', 'negotiation', 'diligence', 'agreement')", (listing_id, buyer_id))

    def events(self):
        rows = self._db().fetch_all(
            "SELECT e.*, u.full_name AS actor_name FROM deal_events e LEFT JOIN users u ON u.id = e.actor_id "
            "WHERE e.deal_id = %s ORDER BY e.id", (self.id,))
        return [{**row, "label": self.STAGES[row["stage"]]} for row in rows]

    # ---------- changing ----------
    @classmethod
    def make_offer(cls, listing, buyer_id, offer, note=""):
        if not listing.is_public or listing.status not in ("active", "under_offer"):
            raise DealError("This business is not for sale right now.")
        if listing.seller_id == buyer_id:
            raise DealError("You cannot make an offer for your own business.")
        with cls._db().transaction() as cur:
            cur.execute("SELECT id FROM listings WHERE id = %s FOR UPDATE", (listing.id,))  # one offer at a time
            cur.fetchall()
            cur.execute("SELECT COUNT(*) AS found FROM deals WHERE listing_id = %s AND buyer_id = %s AND stage IN "
                        "('offer', 'negotiation', 'diligence', 'agreement')", (listing.id, buyer_id))
            if cur.fetchone()["found"]:
                raise DealError("You already have an open offer for this business.")
            cur.execute("INSERT INTO deals (listing_id, buyer_id, offer, note) VALUES (%s, %s, %s, %s)",
                        (listing.id, buyer_id, offer, note))
            new_id = cur.lastrowid
            cls.__log(cur, new_id, buyer_id, "offer", offer)
        return cls.find_for(new_id, buyer_id)

    @staticmethod
    def __log(cur, deal_id, actor_id, stage, offer):
        cur.execute("INSERT INTO deal_events (deal_id, actor_id, stage, offer) VALUES (%s, %s, %s, %s)",
                    (deal_id, actor_id, stage, offer))

    def change_offer(self, user_id, offer):
        """The buyer names a new price while both sides are still talking."""
        if self.side_of(user_id) != "buyer" or self.stage not in ("offer", "negotiation"):
            raise DealError("The price can only be changed by the buyer, before due diligence.")
        with self._db().transaction() as cur:
            cur.execute("UPDATE deals SET offer = %s WHERE id = %s AND stage = %s", (offer, self.id, self.stage))
            if cur.rowcount != 1:
                raise DealError("This deal has just changed. Reload the page.")
            self.__log(cur, self.id, user_id, self.stage, offer)

    def move(self, user_id, stage):
        """Takes the deal one step on. Returns the deals that ended because of it."""
        if stage not in dict(self.steps_for(user_id)):
            raise DealError("That step is not possible now.")
        ended = []
        with self._db().transaction() as cur:
            cur.execute("SELECT id FROM listings WHERE id = %s FOR UPDATE", (self.listing_id,))
            cur.fetchall()
            cur.execute("UPDATE deals SET stage = %s WHERE id = %s AND stage = %s", (stage, self.id, self.stage))
            if cur.rowcount != 1:
                raise DealError("This deal has just changed. Reload the page.")
            self.__log(cur, self.id, user_id, stage, self.offer)
            if stage == "closed":
                cur.execute(self.SELECT + "WHERE d.listing_id = %s AND d.stage IN "
                            "('offer', 'negotiation', 'diligence', 'agreement')", (self.listing_id,))
                ended = [self.from_row(row) for row in cur.fetchall()]
                for deal in ended:
                    cur.execute("UPDATE deals SET stage = 'declined' WHERE id = %s", (deal.id,))
                    self.__log(cur, deal.id, user_id, "declined", deal.offer)
            self.__update_listing(cur, stage)
        return ended

    def __update_listing(self, cur, stage):
        """The listing says whether it is under offer or sold, so buyers are not misled."""
        if stage == "closed":
            cur.execute("UPDATE listings SET status = 'sold' WHERE id = %s", (self.listing_id,))
        elif stage == "negotiation":
            cur.execute("UPDATE listings SET status = 'under_offer' WHERE id = %s AND status = 'active'",
                        (self.listing_id,))
        elif stage in ("declined", "withdrawn") and self.stage != "offer":
            cur.execute("UPDATE listings SET status = 'active' WHERE id = %s AND status = 'under_offer' AND NOT EXISTS "
                        "(SELECT 1 FROM deals WHERE listing_id = %s AND stage IN ('negotiation', 'diligence', "
                        "'agreement'))", (self.listing_id, self.listing_id))
