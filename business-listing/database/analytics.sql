-- =====================================================================
--  Bizznalatics - sales, stock, ads, email and review tables (MySQL 8.0)
--  Run AFTER schema.sql. It only adds what is missing, so it is safe to
--  run on a database that already has data. run.bat does this for you.
-- =====================================================================

USE business_listing;

-- ---------------------------------------------------------------------
-- 13. products : what the business sells and how many are left
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS products (
    id           INT UNSIGNED      NOT NULL AUTO_INCREMENT,
    business_id  INT UNSIGNED      NOT NULL,
    name         VARCHAR(80)       NOT NULL,
    unit_price   DECIMAL(12,2)     NOT NULL,
    unit_cost    DECIMAL(12,2)     NOT NULL,
    stock        INT UNSIGNED      NOT NULL DEFAULT 0,
    lead_days    SMALLINT UNSIGNED NOT NULL DEFAULT 14,  -- days a supplier takes to deliver
    created_at   TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_products_business_name (business_id, name),
    CONSTRAINT fk_products_business FOREIGN KEY (business_id) REFERENCES businesses (id) ON DELETE CASCADE,
    CONSTRAINT chk_products_price   CHECK (unit_price > 0),
    CONSTRAINT chk_products_cost    CHECK (unit_cost >= 0)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 14. sales : one row per sale. The price and cost are copied in, so old
--     sales stay correct when a product's price changes later.
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sales (
    id              BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    business_id     INT UNSIGNED    NOT NULL,
    product_id      INT UNSIGNED    NOT NULL,
    sold_on         DATE            NOT NULL,
    channel         ENUM('store', 'website', 'email', 'facebook', 'google', 'tiktok') NOT NULL,
    payment_method  ENUM('cash', 'esewa', 'khalti', 'fonepay', 'card', 'bank') NOT NULL,
    quantity        INT UNSIGNED    NOT NULL,
    unit_price      DECIMAL(12,2)   NOT NULL,
    unit_cost       DECIMAL(12,2)   NOT NULL,
    PRIMARY KEY (id),
    KEY idx_sales_business_day (business_id, sold_on),
    CONSTRAINT fk_sales_business FOREIGN KEY (business_id) REFERENCES businesses (id) ON DELETE CASCADE,
    CONSTRAINT fk_sales_product  FOREIGN KEY (product_id)  REFERENCES products (id)   ON DELETE CASCADE,
    CONSTRAINT chk_sales_quantity CHECK (quantity > 0)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 15. ad_spend : money spent on adverts, per platform per day
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ad_spend (
    id           INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    business_id  INT UNSIGNED  NOT NULL,
    platform     ENUM('facebook', 'google', 'tiktok') NOT NULL,
    spent_on     DATE          NOT NULL,
    amount       DECIMAL(12,2) NOT NULL,
    clicks       INT UNSIGNED  NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    KEY idx_ads_business_day (business_id, spent_on),
    CONSTRAINT fk_ads_business FOREIGN KEY (business_id) REFERENCES businesses (id) ON DELETE CASCADE,
    CONSTRAINT chk_ads_amount  CHECK (amount > 0)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 16. email_campaigns : how many emails were sent, arrived and were read
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS email_campaigns (
    id           INT UNSIGNED NOT NULL AUTO_INCREMENT,
    business_id  INT UNSIGNED NOT NULL,
    subject      VARCHAR(120) NOT NULL,
    sent_on      DATE         NOT NULL,
    sent         INT UNSIGNED NOT NULL,
    delivered    INT UNSIGNED NOT NULL,
    opened       INT UNSIGNED NOT NULL DEFAULT 0,
    clicked      INT UNSIGNED NOT NULL DEFAULT 0,
    PRIMARY KEY (id),
    KEY idx_emails_business_day (business_id, sent_on),
    CONSTRAINT fk_emails_business FOREIGN KEY (business_id) REFERENCES businesses (id) ON DELETE CASCADE,
    CONSTRAINT chk_emails_order   CHECK (sent > 0 AND delivered <= sent AND opened <= delivered AND clicked <= opened)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- 17. store_reviews : what customers say about the physical store
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS store_reviews (
    id           INT UNSIGNED     NOT NULL AUTO_INCREMENT,
    business_id  INT UNSIGNED     NOT NULL,
    rating       TINYINT UNSIGNED NOT NULL,
    comment      VARCHAR(300)     NULL,
    reviewed_on  DATE             NOT NULL,
    PRIMARY KEY (id),
    KEY idx_reviews_business_day (business_id, reviewed_on),
    CONSTRAINT fk_reviews_business FOREIGN KEY (business_id) REFERENCES businesses (id) ON DELETE CASCADE,
    CONSTRAINT chk_reviews_rating  CHECK (rating BETWEEN 1 AND 5)
) ENGINE = InnoDB;
