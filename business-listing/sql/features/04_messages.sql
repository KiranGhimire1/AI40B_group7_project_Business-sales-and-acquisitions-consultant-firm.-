-- Replies to an inquiry, so a buyer and a seller can talk. The inquiry itself is the first message.
USE business_listing;

CREATE TABLE inquiry_replies (
    id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    inquiry_id  INT UNSIGNED  NOT NULL,
    sender_id   INT UNSIGNED  NOT NULL,
    body        VARCHAR(1000) NOT NULL,
    read_at     DATETIME      NULL,
    created_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_replies_inquiry (inquiry_id, id),
    CONSTRAINT fk_replies_inquiry FOREIGN KEY (inquiry_id) REFERENCES inquiries (id) ON DELETE CASCADE,
    CONSTRAINT fk_replies_sender  FOREIGN KEY (sender_id)  REFERENCES users (id)     ON DELETE CASCADE
) ENGINE = InnoDB;
