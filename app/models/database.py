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

    @staticmethod
    def create_tables():
        """Create the database tables if they do not exist yet, then add the starter data."""
        db = Database()

        # Users (login and register)
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                email VARCHAR(100) NOT NULL UNIQUE,
                password VARCHAR(255) NOT NULL,
                role VARCHAR(20) NOT NULL DEFAULT 'user',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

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

        # Starter data: a demo user (demo@bizzanalytics.com / Demo@1234) ...
        demo = db.fetch_one("SELECT * FROM users WHERE email = %s", ("demo@bizzanalytics.com",))
        if not demo:
            from werkzeug.security import generate_password_hash

            db.execute(
                "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
                ("Demo User", "demo@bizzanalytics.com", generate_password_hash("Demo@1234"), "user"),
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

        db.close()
