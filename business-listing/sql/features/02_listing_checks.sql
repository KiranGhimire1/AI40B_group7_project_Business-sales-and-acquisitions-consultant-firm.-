-- An administrator checks a listing before buyers can see it.
USE business_listing;

ALTER TABLE listings
    ADD COLUMN verification   ENUM('pending', 'approved', 'rejected') NOT NULL DEFAULT 'pending',
    ADD COLUMN reject_reason  VARCHAR(300) NULL,
    ADD COLUMN verified_at    DATETIME NULL;

-- Listings that were already public stay public.
UPDATE listings SET verification = 'approved', verified_at = NOW(), updated_at = updated_at WHERE status <> 'draft';

CREATE OR REPLACE VIEW v_listing_cards AS
SELECT  l.*,
        c.name       AS category_name,
        c.slug       AS category_slug,
        u.full_name  AS seller_name,
        u.email      AS seller_email,
        u.is_active  AS seller_active,
        (SELECT COUNT(*) FROM watchlist w WHERE w.listing_id = l.id) AS watchers
FROM    listings l
JOIN    categories c ON c.id = l.category_id
JOIN    users u      ON u.id = l.seller_id;

CREATE TABLE verification_log (
    id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
    listing_id  INT UNSIGNED NOT NULL,
    admin_id    INT UNSIGNED NULL,
    decision    ENUM('approved', 'rejected') NOT NULL,
    reason      VARCHAR(300) NULL,
    created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_verification_listing (listing_id),
    CONSTRAINT fk_verification_listing FOREIGN KEY (listing_id) REFERENCES listings (id) ON DELETE CASCADE,
    CONSTRAINT fk_verification_admin   FOREIGN KEY (admin_id)   REFERENCES users (id)    ON DELETE SET NULL
) ENGINE = InnoDB;
