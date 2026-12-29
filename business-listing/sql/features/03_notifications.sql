-- The bell in the top bar.
USE business_listing;

-- message is one of our own sentences, so it can be shown in Nepali. detail is a name or title.
CREATE TABLE notifications (
    id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id     INT UNSIGNED NOT NULL,
    kind        ENUM('listing', 'message', 'match', 'deal', 'document', 'meeting', 'support', 'review', 'payment') NOT NULL,
    message     VARCHAR(160) NOT NULL,
    detail      VARCHAR(160) NOT NULL DEFAULT '',
    link        VARCHAR(200) NOT NULL,
    is_read     TINYINT(1)   NOT NULL DEFAULT 0,
    created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_notifications_user (user_id, is_read),
    CONSTRAINT fk_notifications_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;
