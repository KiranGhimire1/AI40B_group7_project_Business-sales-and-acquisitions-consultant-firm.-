-- Public profiles of consultants, and what their clients say about them.
USE business_listing;

CREATE TABLE consultant_profiles (
    user_id     INT UNSIGNED     NOT NULL,
    headline    VARCHAR(120)     NOT NULL,
    about       VARCHAR(1500)    NOT NULL,
    skills      SET('sale', 'valuation', 'tax', 'legal', 'diligence', 'finance') NOT NULL,
    location    VARCHAR(80)      NOT NULL,
    languages   VARCHAR(80)      NOT NULL DEFAULT '',
    years       TINYINT UNSIGNED NOT NULL DEFAULT 0,
    rate        DECIMAL(10,2)    NOT NULL,
    is_visible  TINYINT(1)       NOT NULL DEFAULT 1,
    updated_at  TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id),
    CONSTRAINT fk_consultants_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

CREATE TABLE consultant_reviews (
    id             INT UNSIGNED     NOT NULL AUTO_INCREMENT,
    consultant_id  INT UNSIGNED     NOT NULL,
    author_id      INT UNSIGNED     NOT NULL,
    stars          TINYINT UNSIGNED NOT NULL,
    body           VARCHAR(1000)    NOT NULL,
    is_hidden      TINYINT(1)       NOT NULL DEFAULT 0,
    created_at     TIMESTAMP        NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_reviews_author (consultant_id, author_id),
    CONSTRAINT fk_reviews_consultant FOREIGN KEY (consultant_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_reviews_author     FOREIGN KEY (author_id)     REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT chk_reviews_stars     CHECK (stars BETWEEN 1 AND 5)
) ENGINE = InnoDB;

-- Demo profile
INSERT INTO consultant_profiles (user_id, headline, about, skills, location, languages, years, rate)
SELECT id, 'Selling owner-run businesses in Nepal',
       'I help owners get ready for a sale: clean accounts, a fair price and buyers who can pay. I stay with you from the first meeting to the signature.',
       'sale,valuation,diligence', 'Kathmandu', 'Nepali, English, Hindi', 12, 5000
FROM users WHERE email = 'priya@bizznalatics.com';

CREATE TABLE review_reports (
    review_id    INT UNSIGNED NOT NULL,
    reporter_id  INT UNSIGNED NOT NULL,
    reason       VARCHAR(300) NOT NULL,
    created_at   TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (review_id, reporter_id),
    CONSTRAINT fk_reports_review   FOREIGN KEY (review_id)   REFERENCES consultant_reviews (id) ON DELETE CASCADE,
    CONSTRAINT fk_reports_reporter FOREIGN KEY (reporter_id) REFERENCES users (id)              ON DELETE CASCADE
) ENGINE = InnoDB;
