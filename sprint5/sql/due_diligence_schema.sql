-- =====================================================================================
--  Bizzanalytics | Browse Business + Logout + Profile Management + Buyer Matching
--  MySQL Server 8.0 | MySQL WORKBENCH 8.0 CE
--
--  How to run:  Workbench > connect to your server > File > Open SQL Script... > this file
--               > click the lightning bolt (Execute All) > right-click "Schemas" > Refresh All.
--
--  The Flask app creates the same tables by itself when it starts (Database.create_tables()),
--  so this script is optional: it lets you create, see and check everything in Workbench first.
--  Safe to run more than once, and safe on a database from the first version of the project:
--  it only ADDS what is missing and never deletes data.
-- =====================================================================================

CREATE DATABASE IF NOT EXISTS flask_crud CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE flask_crud;

-- ------------------------------------------------------------------ users
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    password VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'buyer',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Helper: add a column only when it is missing (MySQL 8.0 has no ADD COLUMN IF NOT EXISTS)
DROP PROCEDURE IF EXISTS add_column_if_missing;
DELIMITER $$
CREATE PROCEDURE add_column_if_missing(IN tbl VARCHAR(64), IN col VARCHAR(64), IN definition VARCHAR(255))
BEGIN
    IF NOT EXISTS (SELECT 1 FROM information_schema.COLUMNS
                   WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = tbl AND COLUMN_NAME = col) THEN
        SET @ddl = CONCAT('ALTER TABLE `', tbl, '` ADD COLUMN `', col, '` ', definition);
        PREPARE stmt FROM @ddl;
        EXECUTE stmt;
        DEALLOCATE PREPARE stmt;
    END IF;
END$$
DELIMITER ;

-- Profile Management
CALL add_column_if_missing('users', 'company',  "VARCHAR(100) NOT NULL DEFAULT ''");
CALL add_column_if_missing('users', 'phone',    "VARCHAR(30)  NOT NULL DEFAULT ''");
CALL add_column_if_missing('users', 'location', "VARCHAR(100) NOT NULL DEFAULT ''");
CALL add_column_if_missing('users', 'industry', "VARCHAR(60)  NOT NULL DEFAULT ''");
CALL add_column_if_missing('users', 'bio',      "VARCHAR(300) NOT NULL DEFAULT ''");
CALL add_column_if_missing('users', 'avatar',   "VARCHAR(120) NOT NULL DEFAULT ''");
CALL add_column_if_missing('users', 'pending_email',         'VARCHAR(100) NULL');
CALL add_column_if_missing('users', 'pending_email_token',   'VARCHAR(64)  NULL');
CALL add_column_if_missing('users', 'pending_email_expires', 'DATETIME     NULL');
CALL add_column_if_missing('users', 'notify_offers',    'TINYINT(1) NOT NULL DEFAULT 1');
CALL add_column_if_missing('users', 'notify_deals',     'TINYINT(1) NOT NULL DEFAULT 1');
CALL add_column_if_missing('users', 'notify_marketing', 'TINYINT(1) NOT NULL DEFAULT 0');
CALL add_column_if_missing('users', 'updated_at',       'DATETIME NULL');
DROP PROCEDURE add_column_if_missing;

-- Accounts made by the first version had the role 'user': they are buyers
UPDATE users SET role = 'buyer' WHERE role = 'user';

-- ------------------------------------------------------------------ Browse Business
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

-- ------------------------------------------------------------------ Logout
-- One row per signed-in browser. Only a SHA-256 hash of the browser's token is stored.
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

-- ------------------------------------------------------------------ Buyer Matching
-- What each buyer is looking for. industries and locations are comma separated lists.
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
);

-- ------------------------------------------------------------------ Due Diligence Checklist (Sprint 4)
-- One checklist per buyer and business. The tasks of a new checklist are copied from the template in
-- app/models/checklist_template.py (standard tasks + tasks for the industry); buyers can add their own.
CREATE TABLE IF NOT EXISTS due_diligence_checklists (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    listing_id INT NOT NULL,
    title VARCHAR(200) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'In Progress',   -- In Progress or Completed
    created_at DATETIME NOT NULL,
    updated_at DATETIME NULL,
    UNIQUE KEY uq_checklist_user_listing (user_id, listing_id),
    CONSTRAINT fk_checklist_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    CONSTRAINT fk_checklist_listing FOREIGN KEY (listing_id) REFERENCES business_listing(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS due_diligence_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    checklist_id INT NOT NULL,
    category VARCHAR(40) NOT NULL,                       -- Financial, Tax, Legal, Operations, Customers & Market, Employees, Assets & IP
    title VARCHAR(200) NOT NULL,
    description VARCHAR(500) NOT NULL DEFAULT '',
    status VARCHAR(20) NOT NULL DEFAULT 'Pending',       -- Pending, In Progress, Completed, Not Applicable
    position INT NOT NULL,
    is_custom TINYINT(1) NOT NULL DEFAULT 0,             -- 1 = a task the buyer wrote
    completed_at DATETIME NULL,
    created_at DATETIME NOT NULL,
    updated_at DATETIME NULL,
    INDEX idx_items_checklist (checklist_id, category),
    CONSTRAINT fk_items_checklist FOREIGN KEY (checklist_id) REFERENCES due_diligence_checklists(id) ON DELETE CASCADE
);

-- ------------------------------------------------------------------ sample data
-- Demo logins (password for all of them: Demo@1234)
INSERT IGNORE INTO users (name, email, password, role, company) VALUES
('Demo User',    'demo@bizzanalytics.com',     'scrypt:32768:8:1$J1SJGiGBLzMMR1qd$071baa1a39c0dc63f6f552ee0d3ec5d345088b953a00ac251908f687f81c313b85e2ce7860e28d6bb3e4a0753d905a9e7d966df8c820b26254c107874356bc1f', 'buyer',  'Demo Holdings'),
('Ivy Investor', 'investor@bizzanalytics.com', 'scrypt:32768:8:1$J1SJGiGBLzMMR1qd$071baa1a39c0dc63f6f552ee0d3ec5d345088b953a00ac251908f687f81c313b85e2ce7860e28d6bb3e4a0753d905a9e7d966df8c820b26254c107874356bc1f', 'buyer',  'Ivy Capital'),
('Sam Seller',   'seller@bizzanalytics.com',   'scrypt:32768:8:1$J1SJGiGBLzMMR1qd$071baa1a39c0dc63f6f552ee0d3ec5d345088b953a00ac251908f687f81c313b85e2ce7860e28d6bb3e4a0753d905a9e7d966df8c820b26254c107874356bc1f', 'seller', 'Sam Group');

-- 9 'Verified' businesses are shown to buyers. 'Pending' stays hidden on purpose.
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

-- The demo seller owns four of the businesses
UPDATE business_listing
SET seller_id = (SELECT id FROM users WHERE email = 'seller@bizzanalytics.com')
WHERE seller_id IS NULL
  AND business_name IN ('Riverside Bistro', 'PeakGear Outfitters', 'Summit Roofing Co', 'CloudLedger');

-- Two demo buyers already know what they are looking for
INSERT INTO buyer_preferences (user_id, industries, locations, min_price, max_price, min_revenue, updated_at)
SELECT u.id, p.industries, p.locations, p.min_price, p.max_price, p.min_revenue, NOW()
FROM (
    SELECT 'demo@bizzanalytics.com' AS email, 'Restaurant,Retail,Construction' AS industries, 'TX,CO,AZ' AS locations,
           300000 AS min_price, 1000000 AS max_price, NULL AS min_revenue UNION ALL
    SELECT 'investor@bizzanalytics.com', 'SaaS,Technology,Professional Services', 'Remote,IL', 1000000, 3500000, 500000
) AS p
JOIN users u ON u.email = p.email
WHERE NOT EXISTS (SELECT 1 FROM buyer_preferences x WHERE x.user_id = u.id);

-- ------------------------------------------------------------------ check
SELECT role, COUNT(*) AS users FROM users GROUP BY role;
SELECT status, COUNT(*) AS businesses FROM business_listing GROUP BY status;
SELECT (SELECT COUNT(*) FROM valuation) AS valuations,
       (SELECT COUNT(*) FROM due_diligence_checklists) AS checklists,
       (SELECT COUNT(*) FROM buyer_preferences) AS buyer_preferences,
       (SELECT COUNT(*) FROM user_sessions) AS open_sessions;
