-- Questions to the support team. The first message of a ticket is its first reply.
USE business_listing;

CREATE TABLE support_tickets (
    id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id     INT UNSIGNED NOT NULL,
    subject     VARCHAR(120) NOT NULL,
    category    ENUM('account', 'listing', 'deal', 'payment', 'other') NOT NULL,
    status      ENUM('open', 'answered', 'closed') NOT NULL DEFAULT 'open',
    created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_tickets_status (status, updated_at),
    CONSTRAINT fk_tickets_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

CREATE TABLE ticket_replies (
    id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    ticket_id   INT UNSIGNED  NOT NULL,
    author_id   INT UNSIGNED  NOT NULL,
    body        VARCHAR(2000) NOT NULL,
    created_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_ticketreplies_ticket (ticket_id),
    CONSTRAINT fk_ticketreplies_ticket FOREIGN KEY (ticket_id) REFERENCES support_tickets (id) ON DELETE CASCADE,
    CONSTRAINT fk_ticketreplies_author FOREIGN KEY (author_id) REFERENCES users (id)           ON DELETE CASCADE
) ENGINE = InnoDB;
