-- =====================================================================
--  Bizanalytics - Business Listing platform
--  MySQL 8.0 schema  (run in MySQL Workbench 8.0 CE)
--
--  HOW TO RUN: File > Open SQL Script > choose this file >
--              click the lightning bolt (Execute) or press Ctrl+Shift+Enter.
--  Then run seed.sql the same way for demo data.
--
--  Uses MySQL 8 features: CHECK constraints, STORED generated column,
--  utf8mb4_0900_ai_ci collation, a VIEW, and window functions (in the app).
--  Safe to re-run: it drops and recreates the business_listing database.
-- =====================================================================

DROP DATABASE IF EXISTS business_listing;
CREATE DATABASE business_listing
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_0900_ai_ci;

USE business_listing;

-- ---------------------------------------------------------------------
-- 1. users : every account (sellers, buyers, consultants)
-- ---------------------------------------------------------------------
CREATE TABLE users (
    id             INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    full_name      VARCHAR(80)   NOT NULL,
    email          VARCHAR(120)  NOT NULL,
    password_hash  VARCHAR(255)  NOT NULL,
    role           ENUM('seller', 'buyer', 'consultant') NOT NULL DEFAULT 'buyer',
    phone          VARCHAR(20)   NULL,
    company        VARCHAR(100)  NULL,
    job_title      VARCHAR(100)  NULL,
    bio            VARCHAR(300)  NULL,
    created_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_users_email (email)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 2. activity_log : sign-ins, listing changes, inquiries ...
-- ---------------------------------------------------------------------
CREATE TABLE activity_log (
    id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id     INT UNSIGNED    NOT NULL,
    action      VARCHAR(40)     NOT NULL,
    detail      VARCHAR(150)    NULL,
    ip_address  VARCHAR(45)     NULL,
    created_at  TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_activity_user_time (user_id, created_at),
    CONSTRAINT fk_activity_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 3. categories : industries + the typical EBITDA multiple buyers pay
-- ---------------------------------------------------------------------
CREATE TABLE categories (
    id                SMALLINT UNSIGNED NOT NULL AUTO_INCREMENT,
    name              VARCHAR(60)  NOT NULL,
    slug              VARCHAR(60)  NOT NULL,
    default_multiple  DECIMAL(4,2) NOT NULL DEFAULT 3.00,
    PRIMARY KEY (id),
    UNIQUE KEY uq_categories_name (name),
    UNIQUE KEY uq_categories_slug (slug),
    CONSTRAINT chk_categories_multiple CHECK (default_multiple BETWEEN 0.5 AND 20)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 4. listings : businesses for sale
-- ---------------------------------------------------------------------
CREATE TABLE listings (
    id                INT UNSIGNED      NOT NULL AUTO_INCREMENT,
    seller_id         INT UNSIGNED      NOT NULL,
    category_id       SMALLINT UNSIGNED NOT NULL,
    title             VARCHAR(120)      NOT NULL,
    location          VARCHAR(100)      NOT NULL,
    summary           VARCHAR(300)      NOT NULL,
    description       TEXT              NULL,
    asking_price      DECIMAL(14,2)     NOT NULL,
    annual_revenue    DECIMAL(14,2)     NOT NULL DEFAULT 0,
    ebitda            DECIMAL(14,2)     NOT NULL DEFAULT 0,
    employees         SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    year_established  SMALLINT UNSIGNED NOT NULL,
    status            ENUM('draft', 'active', 'under_offer', 'sold') NOT NULL DEFAULT 'active',
    views             INT UNSIGNED      NOT NULL DEFAULT 0,
    -- MySQL works this out by itself on every insert/update:
    ebitda_margin     DECIMAL(7,2) GENERATED ALWAYS AS (
                          CASE WHEN annual_revenue > 0
                               THEN ROUND(ebitda / annual_revenue * 100, 2)
                               ELSE NULL END
                      ) STORED,
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_listings_status_category (status, category_id),
    KEY idx_listings_seller (seller_id),
    KEY idx_listings_price (asking_price),
    CONSTRAINT fk_listings_seller   FOREIGN KEY (seller_id)   REFERENCES users (id)      ON DELETE CASCADE,
    CONSTRAINT fk_listings_category FOREIGN KEY (category_id) REFERENCES categories (id) ON DELETE RESTRICT,
    CONSTRAINT chk_listings_price   CHECK (asking_price > 0),
    CONSTRAINT chk_listings_revenue CHECK (annual_revenue >= 0),
    CONSTRAINT chk_listings_ebitda  CHECK (ebitda <= annual_revenue),
    CONSTRAINT chk_listings_year    CHECK (year_established BETWEEN 1800 AND 2100)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 5. watchlist : listings a user has saved
-- ---------------------------------------------------------------------
CREATE TABLE watchlist (
    id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id     INT UNSIGNED NOT NULL,
    listing_id  INT UNSIGNED NOT NULL,
    created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_watchlist_user_listing (user_id, listing_id),
    CONSTRAINT fk_watchlist_user    FOREIGN KEY (user_id)    REFERENCES users (id)    ON DELETE CASCADE,
    CONSTRAINT fk_watchlist_listing FOREIGN KEY (listing_id) REFERENCES listings (id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 6. inquiries : buyer -> seller messages about a listing
-- ---------------------------------------------------------------------
CREATE TABLE inquiries (
    id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
    listing_id  INT UNSIGNED NOT NULL,
    sender_id   INT UNSIGNED NOT NULL,
    message     VARCHAR(1000) NOT NULL,
    status      ENUM('new', 'read', 'replied') NOT NULL DEFAULT 'new',
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_inquiries_listing (listing_id, status),
    CONSTRAINT fk_inquiries_listing FOREIGN KEY (listing_id) REFERENCES listings (id) ON DELETE CASCADE,
    CONSTRAINT fk_inquiries_sender  FOREIGN KEY (sender_id)  REFERENCES users (id)    ON DELETE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 7. businesses : the signed-in owner's own company (one per user)
-- ---------------------------------------------------------------------
CREATE TABLE businesses (
    id            INT UNSIGNED      NOT NULL AUTO_INCREMENT,
    owner_id      INT UNSIGNED      NOT NULL,
    name          VARCHAR(120)      NOT NULL,
    category_id   SMALLINT UNSIGNED NOT NULL,
    location      VARCHAR(100)      NOT NULL,
    founded_year  SMALLINT UNSIGNED NOT NULL,
    created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_businesses_owner (owner_id),
    CONSTRAINT fk_businesses_owner    FOREIGN KEY (owner_id)    REFERENCES users (id)      ON DELETE CASCADE,
    CONSTRAINT fk_businesses_category FOREIGN KEY (category_id) REFERENCES categories (id) ON DELETE RESTRICT
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 8. financials : one row per business per fiscal year
-- ---------------------------------------------------------------------
CREATE TABLE financials (
    id                     INT UNSIGNED      NOT NULL AUTO_INCREMENT,
    business_id            INT UNSIGNED      NOT NULL,
    fiscal_year            SMALLINT UNSIGNED NOT NULL,
    revenue                DECIMAL(14,2)     NOT NULL,
    ebitda                 DECIMAL(14,2)     NOT NULL,
    gross_profit           DECIMAL(14,2)     NOT NULL DEFAULT 0,
    recurring_revenue_pct  DECIMAL(5,2)      NOT NULL DEFAULT 0,
    top_customer_pct       DECIMAL(5,2)      NOT NULL DEFAULT 0,
    owner_hours_per_week   TINYINT UNSIGNED  NOT NULL DEFAULT 40,
    marketing_spend        DECIMAL(14,2)     NOT NULL DEFAULT 0,
    new_customers          INT UNSIGNED      NOT NULL DEFAULT 0,
    created_at             TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_financials_business_year (business_id, fiscal_year),
    CONSTRAINT fk_financials_business FOREIGN KEY (business_id) REFERENCES businesses (id) ON DELETE CASCADE,
    CONSTRAINT chk_financials_revenue   CHECK (revenue > 0),
    CONSTRAINT chk_financials_ebitda    CHECK (ebitda <= revenue),
    CONSTRAINT chk_financials_gross     CHECK (gross_profit BETWEEN 0 AND revenue),
    CONSTRAINT chk_financials_recurring CHECK (recurring_revenue_pct BETWEEN 0 AND 100),
    CONSTRAINT chk_financials_top_cust  CHECK (top_customer_pct BETWEEN 0 AND 100),
    CONSTRAINT chk_financials_hours     CHECK (owner_hours_per_week <= 120)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 9. revenue_streams : where the revenue comes from (Revenue Breakdown chart)
-- ---------------------------------------------------------------------
CREATE TABLE revenue_streams (
    id           INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    business_id  INT UNSIGNED  NOT NULL,
    label        VARCHAR(60)   NOT NULL,
    amount       DECIMAL(14,2) NOT NULL,
    PRIMARY KEY (id),
    KEY idx_streams_business (business_id),
    CONSTRAINT fk_streams_business FOREIGN KEY (business_id) REFERENCES businesses (id) ON DELETE CASCADE,
    CONSTRAINT chk_streams_amount  CHECK (amount > 0)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 10. industry_benchmarks : industry medians the dashboard compares against
-- ---------------------------------------------------------------------
CREATE TABLE industry_benchmarks (
    id                INT UNSIGNED      NOT NULL AUTO_INCREMENT,
    category_id       SMALLINT UNSIGNED NOT NULL,
    metric_code       VARCHAR(40)       NOT NULL,
    label             VARCHAR(60)       NOT NULL,
    value             DECIMAL(12,2)     NOT NULL,
    unit              ENUM('pct', 'hrs', 'usd', 'x') NOT NULL DEFAULT 'pct',
    higher_is_better  TINYINT(1)        NOT NULL DEFAULT 1,
    sort_order        TINYINT UNSIGNED  NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    UNIQUE KEY uq_benchmark_category_metric (category_id, metric_code),
    CONSTRAINT fk_benchmarks_category FOREIGN KEY (category_id) REFERENCES categories (id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 11. tip_actions : deal fixes the owner has added to their exit plan
-- ---------------------------------------------------------------------
CREATE TABLE tip_actions (
    id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id     INT UNSIGNED NOT NULL,
    tip_code    VARCHAR(40)  NOT NULL,
    applied_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_tip_user_code (user_id, tip_code),
    CONSTRAINT fk_tips_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 12. contact_messages : the public "Contact Us" form
-- ---------------------------------------------------------------------
CREATE TABLE contact_messages (
    id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    name        VARCHAR(80)   NOT NULL,
    email       VARCHAR(120)  NOT NULL,
    message     VARCHAR(1000) NOT NULL,
    created_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- VIEW used by the listing pages: listing + industry + seller + watcher count
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW v_listing_cards AS
SELECT  l.*,
        c.name       AS category_name,
        c.slug       AS category_slug,
        u.full_name  AS seller_name,
        u.email      AS seller_email,
        (SELECT COUNT(*) FROM watchlist w WHERE w.listing_id = l.id) AS watchers
FROM    listings l
JOIN    categories c ON c.id = l.category_id
JOIN    users u      ON u.id = l.seller_id;

-- ---------------------------------------------------------------------
-- OPTIONAL: a limited MySQL user for the app instead of root.
-- Change the password, then put the same values in config.py.
-- ---------------------------------------------------------------------
-- CREATE USER IF NOT EXISTS 'listing_app'@'localhost' IDENTIFIED BY 'ChangeMe#2026';
-- GRANT SELECT, INSERT, UPDATE, DELETE ON business_listing.* TO 'listing_app'@'localhost';
-- FLUSH PRIVILEGES;

-- Quick checks after running:
-- SHOW TABLES;
-- DESCRIBE listings;
