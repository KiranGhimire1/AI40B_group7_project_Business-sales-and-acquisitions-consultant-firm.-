-- Confidentiality agreements. One signature for each person and listing.
USE business_listing;

CREATE TABLE nda_signatures (
    id          INT UNSIGNED      NOT NULL AUTO_INCREMENT,
    listing_id  INT UNSIGNED      NOT NULL,
    user_id     INT UNSIGNED      NOT NULL,
    signature   VARCHAR(80)       NOT NULL,
    version     TINYINT UNSIGNED  NOT NULL,
    ip_address  VARCHAR(45)       NULL,
    signed_at   TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_nda_listing_user (listing_id, user_id),
    CONSTRAINT fk_nda_listing FOREIGN KEY (listing_id) REFERENCES listings (id) ON DELETE CASCADE,
    CONSTRAINT fk_nda_user    FOREIGN KEY (user_id)    REFERENCES users (id)    ON DELETE CASCADE
) ENGINE = InnoDB;
