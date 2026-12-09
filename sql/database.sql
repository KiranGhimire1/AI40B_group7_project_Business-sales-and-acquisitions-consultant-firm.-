-- =====================================================================================
--  Bizzanalytics (Browse Business + Logout) | MySQL Server 8.0 | MySQL WORKBENCH 8.0 CE
--
--  How to run:  Workbench > connect to your server > File > Open SQL Script... > this file
--               > click the lightning bolt (Execute All) > right-click "Schemas" > Refresh All.
--
--  The Flask app creates the same tables by itself when it starts (Database.create_tables()),
--  so this script is optional: it lets you create, see and check everything in Workbench first.
--  Safe to run more than once: it never changes or deletes existing data.
-- =====================================================================================

CREATE DATABASE IF NOT EXISTS flask_crud CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE flask_crud;

-- ------------------------------------------------------------------ tables
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'user',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Browse Business: the businesses for sale and their valuations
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
);

CREATE TABLE IF NOT EXISTS valuation (
    id INT AUTO_INCREMENT PRIMARY KEY,
    listing_id INT NOT NULL,
    revenue DECIMAL(14,2) NULL,
    profit DECIMAL(14,2) NULL,
    estimated_value DECIMAL(14,2) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_valuation_listing (listing_id),
    CONSTRAINT fk_valuation_listing FOREIGN KEY (listing_id) REFERENCES business_listing(id) ON DELETE CASCADE
);

-- Logout: one row per signed-in browser. Only a SHA-256 hash of the browser's token is stored.
-- Deleting the row ends that login for good.
CREATE TABLE IF NOT EXISTS user_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    token_hash CHAR(64) NOT NULL UNIQUE,
    user_id INT NOT NULL,
    created_at DATETIME NOT NULL,
    expires_at DATETIME NOT NULL,
    INDEX idx_sessions_user (user_id),
    CONSTRAINT fk_sessions_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------------ sample data
-- Demo login:  demo@bizzanalytics.com  /  Demo@1234
INSERT IGNORE INTO users (name, email, password, role)
VALUES ('Demo User', 'demo@bizzanalytics.com', 'scrypt:32768:8:1$ExQLe1y9rMfPwHfG$3b9e6783059c9ef058fe999e3a8c0bafe700fe1eca5226d00448be0280bcda3d3bf7aaa82eed3e6cf87b4b1994118b080ffb622942eb04aef5e8601a1b6b52f3', 'user');

-- 9 'Verified' businesses are shown to buyers. 'Pending' (and 'Rejected') stay hidden on purpose.
INSERT IGNORE INTO business_listing (business_name, industry, location, asking_price, status, description) VALUES
('Riverside Bistro', 'Restaurant', 'Austin, TX', 850000, 'Verified', 'Twelve-year neighbourhood bistro with a loyal dinner crowd, a full liquor licence and a lease to 2031.'),
('CloudLedger', 'SaaS', 'Remote', 3200000, 'Verified', 'Bookkeeping software for small agencies. 2,400 paying accounts and 94% annual retention.'),
('PeakGear Outfitters', 'Retail', 'Denver, CO', 640000, 'Verified', 'Outdoor gear shop with a strong online store and a steady seasonal rental line.'),
('Precision Mold Works', 'Manufacturing', 'Columbus, OH', 2100000, 'Verified', 'Injection-mold tooling for automotive suppliers. Owns its building and 14 CNC machines.'),
('Sterling Advisory Group', 'Professional Services', 'Chicago, IL', 1400000, 'Verified', 'Boutique tax and advisory firm with recurring retainer clients and four senior staff.'),
('Lakeside Dental Clinic', 'Healthcare', 'Madison, WI', 980000, 'Verified', 'Four-chair dental practice with 3,100 active patients and modern imaging equipment.'),
('Summit Roofing Co', 'Construction', 'Phoenix, AZ', 720000, 'Verified', 'Residential and light-commercial roofing contractor with 11 crews and a six-month backlog.'),
('Harborview Realty Group', 'Real Estate', 'Boston, MA', 1600000, 'Verified', 'Residential brokerage with 18 agents and a property-management arm with steady monthly income.'),
('Corner Bakery', 'Restaurant', 'Portland, OR', 310000, 'Verified', 'Small bakery and cafe. Valuation is still being prepared.'),
('Green Valley Agro', 'Agriculture', 'Fresno, CA', 650000, 'Pending', NULL);

-- Valuations (Corner Bakery has none on purpose, so the page shows N/A)
INSERT INTO valuation (listing_id, revenue, profit, estimated_value)
SELECT b.id, v.revenue, v.profit, v.estimated
FROM (
    SELECT 'Riverside Bistro' AS n, 1200000 AS revenue, 310000 AS profit, 900000 AS estimated UNION ALL
    SELECT 'CloudLedger', 800000, 510000, 3400000 UNION ALL
    SELECT 'PeakGear Outfitters', 1400000, 195000, 700000 UNION ALL
    SELECT 'Precision Mold Works', 4200000, 608000, 2300000 UNION ALL
    SELECT 'Sterling Advisory Group', 1800000, 520000, 1500000 UNION ALL
    SELECT 'Lakeside Dental Clinic', 950000, 340000, 1000000 UNION ALL
    SELECT 'Summit Roofing Co', 1600000, 268000, 750000 UNION ALL
    SELECT 'Harborview Realty Group', 2200000, 470000, 1700000
) AS v
JOIN business_listing b ON b.business_name = v.n
WHERE NOT EXISTS (SELECT 1 FROM valuation x WHERE x.listing_id = b.id);

-- ------------------------------------------------------------------ check
SELECT status, COUNT(*) AS businesses FROM business_listing GROUP BY status;
SELECT COUNT(*) AS valuations FROM valuation;
SELECT COUNT(*) AS open_sessions FROM user_sessions;
