-- ============================================================
-- Bizz Analytics - MySQL 8.0 schema (run in MySQL Workbench 8.0 CE)
-- Run the whole file: File > Open SQL Script > Execute (lightning bolt)
-- ============================================================

CREATE DATABASE IF NOT EXISTS bizz_analytics
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE bizz_analytics;

-- ---------------------------------------------------------------
-- users: one row per account (US-03 Profile Management)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id             INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    full_name      VARCHAR(80)   NOT NULL,
    email          VARCHAR(120)  NOT NULL,
    password_hash  VARCHAR(255)  NOT NULL,
    phone          VARCHAR(20)   NULL,
    company        VARCHAR(100)  NULL,
    job_title      VARCHAR(100)  NULL,
    bio            VARCHAR(300)  NULL,
    created_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
                                 ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_users_email (email)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------
-- activity_log: sign-ins, sign-outs, profile changes (US-30 Logout)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS activity_log (
    id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id     INT UNSIGNED    NOT NULL,
    action      VARCHAR(40)     NOT NULL,
    ip_address  VARCHAR(45)     NULL,
    created_at  TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_activity_user_time (user_id, created_at),
    CONSTRAINT fk_activity_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------
-- businesses: listings that can be searched and shared
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS businesses (
    id           INT UNSIGNED   NOT NULL AUTO_INCREMENT,
    seller_id    INT UNSIGNED   NOT NULL,
    title        VARCHAR(100)   NOT NULL,
    category     VARCHAR(40)    NOT NULL,
    location     VARCHAR(80)    NOT NULL,
    price        DECIMAL(14,2)  NOT NULL,
    description  VARCHAR(1000)  NOT NULL,
    status       VARCHAR(10)    NOT NULL DEFAULT 'active',
    share_token  CHAR(22)       CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
    created_at   TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_business_token (share_token),
    KEY idx_business_search (status, category, price),
    CONSTRAINT fk_business_seller
        FOREIGN KEY (seller_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------
-- deals: one buyer's interest in one listing (My Deals)
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS deals (
    id           INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    business_id  INT UNSIGNED  NOT NULL,
    buyer_id     INT UNSIGNED  NOT NULL,
    status       VARCHAR(12)   NOT NULL DEFAULT 'interested',
    created_at   TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at   TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
                               ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_deal_buyer (business_id, buyer_id),
    CONSTRAINT fk_deal_business
        FOREIGN KEY (business_id) REFERENCES businesses (id) ON DELETE CASCADE,
    CONSTRAINT fk_deal_buyer
        FOREIGN KEY (buyer_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------
-- messages: chat between the buyer and seller of a deal
-- ---------------------------------------------------------------
CREATE TABLE IF NOT EXISTS messages (
    id          BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    deal_id     INT UNSIGNED    NOT NULL,
    sender_id   INT UNSIGNED    NOT NULL,
    body        VARCHAR(1000)   NOT NULL,
    is_read     TINYINT(1)      NOT NULL DEFAULT 0,
    created_at  TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_message_deal (deal_id, id),
    CONSTRAINT fk_message_deal
        FOREIGN KEY (deal_id) REFERENCES deals (id) ON DELETE CASCADE,
    CONSTRAINT fk_message_sender
        FOREIGN KEY (sender_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- ---------------------------------------------------------------
-- OPTIONAL: a limited MySQL user for the app instead of root.
-- Change the password, then put the same one in config.py / DB_PASSWORD.
-- ---------------------------------------------------------------
-- CREATE USER IF NOT EXISTS 'bizz_app'@'localhost' IDENTIFIED BY 'ChangeMe#2026';
-- GRANT SELECT, INSERT, UPDATE, DELETE ON bizz_analytics.* TO 'bizz_app'@'localhost';
-- FLUSH PRIVILEGES;

-- Quick checks after running:
-- SHOW TABLES;
-- DESCRIBE users;
-- SELECT * FROM users;
