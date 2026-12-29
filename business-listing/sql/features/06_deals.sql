-- An offer for a listing and everything that happens to it, until the business is sold.
USE business_listing;

CREATE TABLE deals (
    id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    listing_id  INT UNSIGNED  NOT NULL,
    buyer_id    INT UNSIGNED  NOT NULL,
    offer       DECIMAL(14,2) NOT NULL,
    note        VARCHAR(500)  NOT NULL DEFAULT '',
    stage       ENUM('offer', 'negotiation', 'diligence', 'agreement', 'closed', 'declined', 'withdrawn') NOT NULL DEFAULT 'offer',
    created_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_deals_listing (listing_id, stage),
    KEY idx_deals_buyer (buyer_id),
    CONSTRAINT fk_deals_listing FOREIGN KEY (listing_id) REFERENCES listings (id) ON DELETE CASCADE,
    CONSTRAINT fk_deals_buyer   FOREIGN KEY (buyer_id)   REFERENCES users (id)    ON DELETE CASCADE,
    CONSTRAINT chk_deals_offer  CHECK (offer > 0)
) ENGINE = InnoDB;

CREATE TABLE deal_events (
    id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    deal_id     INT UNSIGNED  NOT NULL,
    actor_id    INT UNSIGNED  NULL,
    stage       VARCHAR(20)   NOT NULL,
    offer       DECIMAL(14,2) NOT NULL,
    created_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_events_deal (deal_id),
    CONSTRAINT fk_events_deal  FOREIGN KEY (deal_id)  REFERENCES deals (id) ON DELETE CASCADE,
    CONSTRAINT fk_events_actor FOREIGN KEY (actor_id) REFERENCES users (id) ON DELETE SET NULL
) ENGINE = InnoDB;
