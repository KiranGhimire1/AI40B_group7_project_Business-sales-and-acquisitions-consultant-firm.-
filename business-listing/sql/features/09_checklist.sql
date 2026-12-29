-- What the buyer checks before buying. Every deal gets its own copy of the list.
USE business_listing;

CREATE TABLE diligence_items (
    id        INT UNSIGNED      NOT NULL AUTO_INCREMENT,
    deal_id   INT UNSIGNED      NOT NULL,
    position  SMALLINT UNSIGNED NOT NULL,
    category  VARCHAR(40)       NOT NULL,
    title     VARCHAR(120)      NOT NULL,
    hint      VARCHAR(200)      NOT NULL DEFAULT '',
    is_own    TINYINT(1)        NOT NULL DEFAULT 0,
    done_at   DATETIME          NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_items_deal_position (deal_id, position),
    CONSTRAINT fk_items_deal FOREIGN KEY (deal_id) REFERENCES deals (id) ON DELETE CASCADE
) ENGINE = InnoDB;

CREATE TABLE diligence_notes (
    id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    item_id     INT UNSIGNED  NOT NULL,
    author_id   INT UNSIGNED  NOT NULL,
    body        VARCHAR(500)  NOT NULL,
    created_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_notes_item (item_id),
    CONSTRAINT fk_notes_item   FOREIGN KEY (item_id)   REFERENCES diligence_items (id) ON DELETE CASCADE,
    CONSTRAINT fk_notes_author FOREIGN KEY (author_id) REFERENCES users (id)           ON DELETE CASCADE
) ENGINE = InnoDB;
