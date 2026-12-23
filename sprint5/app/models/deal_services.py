"""Deal services: payments and due-diligence persistence for MySQL 8.0."""
from decimal import Decimal
from app.models.database import Database

class DealServices:
    """Encapsulates SQL persistence; all values use parameterised queries."""

    @staticmethod
    def ensure_schema():
        db = Database()
        try:
            db.execute("""
                CREATE TABLE IF NOT EXISTS payments (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY,
                    user_id INT NOT NULL,
                    reference_code VARCHAR(40) NOT NULL UNIQUE,
                    description VARCHAR(180) NOT NULL,
                    amount DECIMAL(12,2) NOT NULL,
                    currency CHAR(3) NOT NULL DEFAULT 'NPR',
                    provider VARCHAR(30) NOT NULL DEFAULT 'manual',
                    status ENUM('pending','paid','failed','refunded') NOT NULL DEFAULT 'pending',
                    gateway_reference VARCHAR(120) NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    paid_at DATETIME NULL,
                    INDEX idx_payment_user (user_id, created_at)
                ) ENGINE=InnoDB
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS diligence_cases (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY,
                    listing_id INT NOT NULL,
                    buyer_id INT NOT NULL,
                    seller_id INT NULL,
                    title VARCHAR(180) NOT NULL,
                    status ENUM('in_progress','submitted','approved','needs_changes') NOT NULL DEFAULT 'in_progress',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY uq_diligence_pair (listing_id, buyer_id)
                ) ENGINE=InnoDB
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS diligence_items (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY,
                    case_id BIGINT NOT NULL,
                    category ENUM('financial','legal','operational') NOT NULL,
                    item_title VARCHAR(180) NOT NULL,
                    guidance VARCHAR(500) NOT NULL DEFAULT '',
                    is_complete TINYINT(1) NOT NULL DEFAULT 0,
                    evidence_path VARCHAR(255) NULL,
                    reviewer_note VARCHAR(500) NULL,
                    reviewed_by INT NULL,
                    reviewed_at DATETIME NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    CONSTRAINT fk_diligence_item_case FOREIGN KEY (case_id)
                        REFERENCES diligence_cases(id) ON DELETE CASCADE,
                    INDEX idx_diligence_case (case_id, category)
                ) ENGINE=InnoDB
            """)
        finally:
            db.close()

    @staticmethod
    def create_payment(user_id, reference, description, amount, currency="NPR", provider="manual"):
        db = Database()
        try:
            db.execute("""INSERT INTO payments
                (user_id, reference_code, description, amount, currency, provider, status)
                VALUES (%s,%s,%s,%s,%s,%s,'pending')""",
                (user_id, reference, description, amount, currency, provider))
            return db.fetch_one("SELECT * FROM payments WHERE reference_code=%s", (reference,))
        finally:
            db.close()

    @staticmethod
    def payments_for(user_id):
        db = Database()
        try:
            return db.fetch_all("SELECT * FROM payments WHERE user_id=%s ORDER BY created_at DESC", (user_id,))
        finally:
            db.close()

    @staticmethod
    def payment_for(user_id, payment_id):
        db = Database()
        try:
            return db.fetch_one("SELECT * FROM payments WHERE id=%s AND user_id=%s", (payment_id,user_id))
        finally:
            db.close()

    @staticmethod
    def update_payment_status(payment_id, user_id, status):
        db = Database()
        try:
            db.execute("""UPDATE payments SET status=%s, paid_at=IF(%s='paid',NOW(),paid_at)
                WHERE id=%s AND user_id=%s AND status='pending'""", (status,status,payment_id,user_id))
        finally:
            db.close()

    @staticmethod
    def create_case(listing_id, buyer_id, seller_id, title):
        db = Database()
        try:
            db.execute("""INSERT INTO diligence_cases (listing_id,buyer_id,seller_id,title)
                VALUES (%s,%s,%s,%s) ON DUPLICATE KEY UPDATE title=VALUES(title)""",
                (listing_id,buyer_id,seller_id,title))
            case = db.fetch_one("SELECT * FROM diligence_cases WHERE listing_id=%s AND buyer_id=%s",
                                (listing_id,buyer_id))
            count = db.fetch_one("SELECT COUNT(*) AS n FROM diligence_items WHERE case_id=%s", (case["id"],))
            if not count["n"]:
                defaults = [
                    ("financial","Last 3 years of financial statements","Income statement, balance sheet and cash-flow statements."),
                    ("financial","Tax filings and liabilities","Tax returns, tax clearance and outstanding liabilities."),
                    ("financial","Revenue and customer concentration","Revenue breakdown and top customer dependencies."),
                    ("legal","Company registration and ownership","Registration certificate, share register and beneficial ownership."),
                    ("legal","Licences, permits and litigation","Current permits, material contracts and disclosed disputes."),
                    ("legal","Employment and regulatory compliance","Employment records and applicable regulatory compliance."),
                    ("operational","Key supplier and customer contracts","Material supplier agreements and customer contracts."),
                    ("operational","Assets, equipment and premises","Asset register, leases, maintenance and insurance."),
                    ("operational","Staffing and operating procedures","Organisation chart, key-person dependencies and SOPs.")
                ]
                for category, title, guidance in defaults:
                    db.execute("""INSERT INTO diligence_items (case_id,category,item_title,guidance)
                                  VALUES (%s,%s,%s,%s)""",(case["id"],category,title,guidance))
            return case
        finally:
            db.close()

    @staticmethod
    def case_for_user(case_id, user_id, role):
        db = Database()
        try:
            if role == "consultant":
                return db.fetch_one("SELECT * FROM diligence_cases WHERE id=%s",(case_id,))
            return db.fetch_one("""SELECT * FROM diligence_cases
                WHERE id=%s AND (buyer_id=%s OR seller_id=%s)""",(case_id,user_id,user_id))
        finally:
            db.close()

    @staticmethod
    def items(case_id):
        db = Database()
        try:
            return db.fetch_all("SELECT * FROM diligence_items WHERE case_id=%s ORDER BY FIELD(category,'financial','legal','operational'),id",(case_id,))
        finally:
            db.close()

    @staticmethod
    def update_item(case_id, item_id, complete, evidence_path=None):
        db = Database()
        try:
            db.execute("""UPDATE diligence_items SET is_complete=%s,
                evidence_path=COALESCE(%s,evidence_path) WHERE id=%s AND case_id=%s""",
                (1 if complete else 0,evidence_path,item_id,case_id))
        finally:
            db.close()

    @staticmethod
    def review_item(case_id, item_id, reviewer_id, note):
        db = Database()
        try:
            db.execute("""UPDATE diligence_items SET reviewer_note=%s,reviewed_by=%s,reviewed_at=NOW()
                WHERE id=%s AND case_id=%s""",(note,reviewer_id,item_id,case_id))
        finally:
            db.close()

    @staticmethod
    def update_case_status(case_id, status):
        db = Database()
        try:
            db.execute("UPDATE diligence_cases SET status=%s WHERE id=%s",(status,case_id))
        finally:
            db.close()
