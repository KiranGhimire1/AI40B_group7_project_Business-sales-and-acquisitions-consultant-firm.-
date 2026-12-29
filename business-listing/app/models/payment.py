import secrets

from app.models.consultant import Consultant
from app.models.record import Record


class PaymentError(Exception):
    """A payment that is not possible. The message can be shown to the person."""


class Payment(Record):
    """A test payment. The states come from Kiran's payment module: pending, then paid or failed, and never back.

    A bill says what has to be paid. It is always worked out here from the deal or the meeting, never from the form.
    """

    TABLE = "payments"
    METHODS = {"esewa": "eSewa", "khalti": "Khalti"}
    STATUSES = {"pending": "Not finished", "paid": "Paid", "failed": "Failed"}
    ADVANCE_PERCENT = 10
    SELECT = ("SELECT p.*, a.full_name AS payer_name, b.full_name AS payee_name FROM payments p "
              "JOIN users a ON a.id = p.payer_id JOIN users b ON b.id = p.payee_id ")

    @property
    def status_label(self):
        return self.STATUSES[self.status]

    @property
    def method_label(self):
        return self.METHODS[self.method]

    # ---------- bills ----------
    @classmethod
    def deal_bill(cls, deal):
        """The buyer pays an advance once both sides agree. None at any other stage."""
        if deal.stage != "agreement":
            return None
        return {"kind": "Advance for a business", "title": deal.title, "payer_id": deal.buyer_id,
                "payee_id": deal.seller_id, "payee_name": deal.seller_name, "deal_id": deal.id, "meeting_id": None,
                "amount": round(float(deal.offer) * cls.ADVANCE_PERCENT / 100, 2)}

    @classmethod
    def meeting_bills(cls, meeting):
        """The person who planned a meeting pays each consultant who said yes, for the length of the meeting."""
        if meeting.is_cancelled:
            return []
        bills = []
        for person in meeting.people():
            consultant = Consultant.find_public(person["user_id"])
            if consultant and person["answer"] == "yes" and consultant.id != meeting.owner_id:
                bills.append({"kind": "Consultation", "title": meeting.title, "payer_id": meeting.owner_id,
                              "payee_id": consultant.id, "payee_name": consultant.full_name, "deal_id": None,
                              "meeting_id": meeting.id,
                              "amount": round(float(consultant.rate) * meeting.minutes / 60, 2)})
        return bills

    @classmethod
    def paid_for(cls, bill):
        return cls.__find(bill, "paid")

    @classmethod
    def __find(cls, bill, status):
        return cls._one(cls.SELECT + "WHERE p.payer_id = %s AND p.payee_id = %s AND p.deal_id <=> %s "
                        "AND p.meeting_id <=> %s AND p.status = %s ORDER BY p.id DESC LIMIT 1",
                        (bill["payer_id"], bill["payee_id"], bill["deal_id"], bill["meeting_id"], status))

    # ---------- reading ----------
    @classmethod
    def for_user(cls, user_id):
        """What this person paid, and the money that reached them."""
        return cls._all(cls.SELECT + "WHERE p.payer_id = %s OR (p.payee_id = %s AND p.status = 'paid') "
                        "ORDER BY p.id DESC", (user_id, user_id))

    @classmethod
    def find_for(cls, payment_id, user_id):
        return cls._one(cls.SELECT + "WHERE p.id = %s AND (p.payer_id = %s OR (p.payee_id = %s AND p.status = 'paid'))",
                        (payment_id, user_id, user_id))

    # ---------- paying ----------
    @classmethod
    def start(cls, bill, method):
        """Opens a payment, or goes on with the one that was not finished."""
        if cls.paid_for(bill):
            raise PaymentError("This is already paid.")
        waiting = cls.__find(bill, "pending")
        if waiting:
            cls._db().execute("UPDATE payments SET method = %s, amount = %s WHERE id = %s AND status = 'pending'",
                              (method, bill["amount"], waiting.id))
            return waiting.id
        return cls._db().execute(
            "INSERT INTO payments (reference, payer_id, payee_id, deal_id, meeting_id, title, amount, method) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (f"TEST-{secrets.token_hex(5).upper()}", bill["payer_id"], bill["payee_id"], bill["deal_id"],
             bill["meeting_id"], bill["title"], bill["amount"], method))[0]

    def finish(self, paid):
        """Marks the payment once. Nobody can pay twice for the same thing, also from two windows."""
        with self._db().transaction() as cur:
            cur.execute("SELECT id FROM users WHERE id = %s FOR UPDATE", (self.payer_id,))
            cur.fetchall()
            cur.execute("SELECT COUNT(*) AS found FROM payments WHERE payer_id = %s AND payee_id = %s AND deal_id <=> %s "
                        "AND meeting_id <=> %s AND status = 'paid'",
                        (self.payer_id, self.payee_id, self.deal_id, self.meeting_id))
            if cur.fetchone()["found"]:
                raise PaymentError("This is already paid.")
            cur.execute("UPDATE payments SET status = %s, paid_at = IF(%s, NOW(), NULL) WHERE id = %s AND status = 'pending'",
                        ("paid" if paid else "failed", paid, self.id))
            if cur.rowcount != 1:
                raise PaymentError("This payment is already finished.")
