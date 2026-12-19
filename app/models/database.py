import pymysql
import config


class Database:
    """Handles all MySQL work for the app."""

    def __init__(self):
        """Open a database connection when the object is created."""
        self.__connection = pymysql.connect(
            host=config.MYSQL_HOST,
            user=config.MYSQL_USER,
            password=config.MYSQL_PASSWORD,
            database=config.MYSQL_DATABASE,
            cursorclass=pymysql.cursors.DictCursor,
        )

    def fetch_one(self, query, params=None):
        """Run a query and return ONE result (or None)."""
        cursor = self.__connection.cursor()
        cursor.execute(query, params)
        result = cursor.fetchone()
        cursor.close()
        return result

    def fetch_all(self, query, params=None):
        """Run a query and return ALL results as a list."""
        cursor = self.__connection.cursor()
        cursor.execute(query, params)
        results = cursor.fetchall()
        cursor.close()
        return results

    def execute(self, query, params=None):
        """Run a query that changes data (INSERT, UPDATE, DELETE)."""
        cursor = self.__connection.cursor()
        cursor.execute(query, params)
        self.__connection.commit()
        cursor.close()

    def close(self):
        """Close the database connection."""
        self.__connection.close()

    def add_column_if_missing(self, table, column, definition):
        """MySQL 8.0 has no 'ADD COLUMN IF NOT EXISTS', so ask first. This lets an older database grow."""
        found = self.fetch_one(
            "SELECT COUNT(*) AS total FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s AND COLUMN_NAME = %s",
            (table, column),
        )
        if found["total"] == 0:
            self.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")

    @staticmethod
    def create_tables():
        """Create the database tables if they do not exist yet, add new columns to old tables,
        then add the starter data."""
        db = Database()

        # Users (login, register and profile)
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) NOT NULL UNIQUE,
                password VARCHAR(255) NOT NULL,
                role VARCHAR(20) NOT NULL DEFAULT 'buyer',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # Profile Management: the extra columns (added to an older users table too)
        for column, definition in (
            ("company", "VARCHAR(100) NOT NULL DEFAULT ''"),
            ("phone", "VARCHAR(30) NOT NULL DEFAULT ''"),
            ("location", "VARCHAR(100) NOT NULL DEFAULT ''"),
            ("industry", "VARCHAR(60) NOT NULL DEFAULT ''"),
            ("bio", "VARCHAR(300) NOT NULL DEFAULT ''"),
            ("avatar", "VARCHAR(120) NOT NULL DEFAULT ''"),
            ("pending_email", "VARCHAR(100) NULL"),
            ("pending_email_token", "VARCHAR(64) NULL"),
            ("pending_email_expires", "DATETIME NULL"),
            ("notify_offers", "TINYINT(1) NOT NULL DEFAULT 1"),
            ("notify_deals", "TINYINT(1) NOT NULL DEFAULT 1"),
            ("notify_marketing", "TINYINT(1) NOT NULL DEFAULT 0"),
            ("updated_at", "DATETIME NULL"),
        ):
            db.add_column_if_missing("users", column, definition)
        # Accounts made by the first version had the role 'user': they are buyers
        db.execute("UPDATE users SET role = 'buyer' WHERE role = 'user'")

        # Browse Business: the businesses for sale and their valuations
        db.execute("""
            CREATE TABLE IF NOT EXISTS business_listing (
                id INT AUTO_INCREMENT PRIMARY KEY,
                seller_id INT NULL,
                business_name VARCHAR(150) NOT NULL UNIQUE,
                industry VARCHAR(80) NOT NULL,
                location VARCHAR(120) NOT NULL,
                asking_price DECIMAL(14,2) NOT NULL,
                status VARCHAR(30) NOT NULL DEFAULT 'Pending',
                description TEXT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_listing_status_industry (status, industry),
                CONSTRAINT fk_listing_seller FOREIGN KEY (seller_id) REFERENCES users(id) ON DELETE SET NULL
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS valuation (
                id INT AUTO_INCREMENT PRIMARY KEY,
                listing_id INT NOT NULL,
                revenue DECIMAL(14,2) NULL,
                profit DECIMAL(14,2) NULL,
                estimated_value DECIMAL(14,2) NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_valuation_listing (listing_id),
                CONSTRAINT fk_valuation_listing FOREIGN KEY (listing_id) REFERENCES business_listing(id) ON DELETE CASCADE
            )
        """)

        # Logout: one row per signed-in browser. Deleting the row ends that login.
        db.execute("""
            CREATE TABLE IF NOT EXISTS user_sessions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                token_hash CHAR(64) NOT NULL UNIQUE,
                user_id INT NOT NULL,
                created_at DATETIME NOT NULL,
                expires_at DATETIME NOT NULL,
                INDEX idx_sessions_user (user_id),
                CONSTRAINT fk_sessions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        # Buyer Matching: what each buyer is looking for
        db.execute("""
            CREATE TABLE IF NOT EXISTS buyer_preferences (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL UNIQUE,
                industries VARCHAR(255) NOT NULL DEFAULT '',
                locations VARCHAR(255) NOT NULL DEFAULT '',
                min_price DECIMAL(14,2) NULL,
                max_price DECIMAL(14,2) NULL,
                min_revenue DECIMAL(14,2) NULL,
                min_profit DECIMAL(14,2) NULL,
                updated_at DATETIME NULL,
                CONSTRAINT fk_preferences_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        """)

        # Due Diligence Checklist: one checklist per buyer and business, and its tasks
        db.execute("""
            CREATE TABLE IF NOT EXISTS due_diligence_checklists (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                listing_id INT NOT NULL,
                title VARCHAR(200) NOT NULL,
                status VARCHAR(20) NOT NULL DEFAULT 'In Progress',
                created_at DATETIME NOT NULL,
                updated_at DATETIME NULL,
                UNIQUE KEY uq_checklist_user_listing (user_id, listing_id),
                CONSTRAINT fk_checklist_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                CONSTRAINT fk_checklist_listing FOREIGN KEY (listing_id) REFERENCES business_listing(id) ON DELETE CASCADE
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS due_diligence_items (
                id INT AUTO_INCREMENT PRIMARY KEY,
                checklist_id INT NOT NULL,
                category VARCHAR(40) NOT NULL,
                title VARCHAR(200) NOT NULL,
                description VARCHAR(500) NOT NULL DEFAULT '',
                status VARCHAR(20) NOT NULL DEFAULT 'Pending',
                position INT NOT NULL,
                is_custom TINYINT(1) NOT NULL DEFAULT 0,
                completed_at DATETIME NULL,
                created_at DATETIME NOT NULL,
                updated_at DATETIME NULL,
                INDEX idx_items_checklist (checklist_id, category),
                CONSTRAINT fk_items_checklist FOREIGN KEY (checklist_id) REFERENCES due_diligence_checklists(id) ON DELETE CASCADE
            )
        """)

        # Starter data: demo users (password for all of them: Demo@1234) ...
        from werkzeug.security import generate_password_hash

        demo_password = generate_password_hash("Demo@1234")
        for name, email, role, company in (
            ("Demo User", "demo@bizzanalytics.com", "buyer", "Demo Holdings"),
            ("Ivy Investor", "investor@bizzanalytics.com", "buyer", "Ivy Capital"),
            ("Sam Seller", "seller@bizzanalytics.com", "seller", "Sam Group"),
        ):
            if not db.fetch_one("SELECT id FROM users WHERE email = %s", (email,)):
                db.execute(
                    "INSERT INTO users (name, email, password, role, company) VALUES (%s, %s, %s, %s, %s)",
                    (name, email, demo_password, role, company),
                )

        # ... and sample businesses (only when the table is empty)
        if db.fetch_one("SELECT COUNT(*) AS total FROM business_listing")["total"] == 0:
            samples = (
                # name, industry, location, asking price, status, description, revenue, profit, estimated value
                ("Riverside Bistro", "Restaurant", "Austin, TX", 850000, "Verified",
                 "Twelve-year neighbourhood bistro with a loyal dinner crowd, a full liquor licence and a lease to 2031.",
                 1200000, 310000, 900000),
                ("CloudLedger", "SaaS", "Remote", 3200000, "Verified",
                 "Bookkeeping software for small agencies. 2,400 paying accounts and 94% annual retention.",
                 800000, 510000, 3400000),
                ("PeakGear Outfitters", "Retail", "Denver, CO", 640000, "Verified",
                 "Outdoor gear shop with a strong online store and a steady seasonal rental line.",
                 1400000, 195000, 700000),
                ("Precision Mold Works", "Manufacturing", "Columbus, OH", 2100000, "Verified",
                 "Injection-mold tooling for automotive suppliers. Owns its building and 14 CNC machines.",
                 4200000, 608000, 2300000),
                ("Sterling Advisory Group", "Professional Services", "Chicago, IL", 1400000, "Verified",
                 "Boutique tax and advisory firm with recurring retainer clients and four senior staff.",
                 1800000, 520000, 1500000),
                ("Lakeside Dental Clinic", "Healthcare", "Madison, WI", 980000, "Verified",
                 "Four-chair dental practice with 3,100 active patients and modern imaging equipment.",
                 950000, 340000, 1000000),
                ("Summit Roofing Co", "Construction", "Phoenix, AZ", 720000, "Verified",
                 "Residential and light-commercial roofing contractor with 11 crews and a six-month backlog.",
                 1600000, 268000, 750000),
                ("Harborview Realty Group", "Real Estate", "Boston, MA", 1600000, "Verified",
                 "Residential brokerage with 18 agents and a property-management arm with steady monthly income.",
                 2200000, 470000, 1700000),
                ("Corner Bakery", "Restaurant", "Portland, OR", 310000, "Verified",
                 "Small bakery and cafe. Valuation is still being prepared.", None, None, None),
                ("Green Valley Agro", "Agriculture", "Fresno, CA", 650000, "Pending", None, None, None, None),
            )
            for name, industry, location, asking, status, description, revenue, profit, estimated in samples:
                db.execute(
                    "INSERT INTO business_listing (business_name, industry, location, asking_price, status, description) "
                    "VALUES (%s, %s, %s, %s, %s, %s)",
                    (name, industry, location, asking, status, description),
                )
                if revenue is not None:
                    listing = db.fetch_one("SELECT id FROM business_listing WHERE business_name = %s", (name,))
                    db.execute(
                        "INSERT INTO valuation (listing_id, revenue, profit, estimated_value) VALUES (%s, %s, %s, %s)",
                        (listing["id"], revenue, profit, estimated),
                    )

        # The demo seller owns four of the sample businesses (so the seller view of Buyer Matching has data)
        seller = db.fetch_one("SELECT id FROM users WHERE email = %s", ("seller@bizzanalytics.com",))
        for name in ("Riverside Bistro", "PeakGear Outfitters", "Summit Roofing Co", "CloudLedger"):
            db.execute("UPDATE business_listing SET seller_id = %s WHERE business_name = %s AND seller_id IS NULL",
                       (seller["id"], name))

        # Two demo buyers already know what they are looking for
        for email, industries, locations, min_price, max_price, min_revenue in (
            ("demo@bizzanalytics.com", "Restaurant,Retail,Construction", "TX,CO,AZ", 300000, 1000000, None),
            ("investor@bizzanalytics.com", "SaaS,Technology,Professional Services", "Remote,IL", 1000000, 3500000, 500000),
        ):
            buyer = db.fetch_one("SELECT id FROM users WHERE email = %s", (email,))
            if not db.fetch_one("SELECT id FROM buyer_preferences WHERE user_id = %s", (buyer["id"],)):
                db.execute(
                    "INSERT INTO buyer_preferences (user_id, industries, locations, min_price, max_price, min_revenue, updated_at) "
                    "VALUES (%s, %s, %s, %s, %s, %s, NOW())",
                    (buyer["id"], industries, locations, min_price, max_price, min_revenue),
                )

        db.close()
