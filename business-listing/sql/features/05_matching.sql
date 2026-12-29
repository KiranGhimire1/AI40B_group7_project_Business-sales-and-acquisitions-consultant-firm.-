-- What each buyer is looking for. From Kiran's buyer matching in sprint 5.
USE business_listing;

CREATE TABLE buyer_preferences (
    id           INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    user_id      INT UNSIGNED  NOT NULL,
    category_ids VARCHAR(120)  NOT NULL DEFAULT '',
    locations    VARCHAR(200)  NOT NULL DEFAULT '',
    min_price    DECIMAL(14,2) NULL,
    max_price    DECIMAL(14,2) NULL,
    min_revenue  DECIMAL(14,2) NULL,
    min_ebitda   DECIMAL(14,2) NULL,
    updated_at   TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_preferences_user (user_id),
    CONSTRAINT fk_preferences_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- Demo: Michael looks for software and retail in the Kathmandu valley.
INSERT INTO buyer_preferences (user_id, category_ids, locations, max_price, min_revenue)
SELECT id, '2,3,8', 'Kathmandu, Lalitpur', 700000000, 100000000 FROM users WHERE email = 'michael@bizznalatics.com';
