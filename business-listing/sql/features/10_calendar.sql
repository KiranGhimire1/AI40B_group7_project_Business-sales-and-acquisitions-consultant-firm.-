-- Meetings. All times are Nepal time.
USE business_listing;

CREATE TABLE meetings (
    id          INT UNSIGNED      NOT NULL AUTO_INCREMENT,
    owner_id    INT UNSIGNED      NOT NULL,
    title       VARCHAR(120)      NOT NULL,
    place       VARCHAR(200)      NOT NULL DEFAULT '',
    notes       VARCHAR(1000)     NOT NULL DEFAULT '',
    start_at    DATETIME          NOT NULL,
    end_at      DATETIME          NOT NULL,
    remind      SMALLINT UNSIGNED NOT NULL DEFAULT 0,
    status      ENUM('planned', 'cancelled') NOT NULL DEFAULT 'planned',
    created_at  TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_meetings_start (start_at),
    CONSTRAINT fk_meetings_owner FOREIGN KEY (owner_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT chk_meetings_time CHECK (end_at > start_at)
) ENGINE = InnoDB;

-- The one who plans a meeting is in this table too, with the answer 'yes'.
CREATE TABLE meeting_people (
    meeting_id  INT UNSIGNED NOT NULL,
    user_id     INT UNSIGNED NOT NULL,
    answer      ENUM('waiting', 'yes', 'no') NOT NULL DEFAULT 'waiting',
    reminded    TINYINT(1)   NOT NULL DEFAULT 0,
    PRIMARY KEY (meeting_id, user_id),
    KEY idx_people_user (user_id),
    CONSTRAINT fk_people_meeting FOREIGN KEY (meeting_id) REFERENCES meetings (id) ON DELETE CASCADE,
    CONSTRAINT fk_people_user    FOREIGN KEY (user_id)    REFERENCES users (id)    ON DELETE CASCADE
) ENGINE = InnoDB;
