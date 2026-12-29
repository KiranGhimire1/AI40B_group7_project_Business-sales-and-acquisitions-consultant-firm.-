-- Password reset links, the admin role and suspended accounts.
-- Every file in this folder is run once by app/models/database/setup.py, on new and existing databases.
-- Only the last CREATE TABLE marks a file as done, so it comes after everything that changes a table.
USE business_listing;

ALTER TABLE users
    MODIFY role ENUM('seller', 'buyer', 'consultant', 'admin') NOT NULL DEFAULT 'buyer',
    ADD COLUMN is_active TINYINT(1) NOT NULL DEFAULT 1;

-- Only the SHA-256 of a link is kept, so nobody can use what is stored here.
CREATE TABLE password_resets (
    id          INT UNSIGNED NOT NULL AUTO_INCREMENT,
    user_id     INT UNSIGNED NOT NULL,
    token_hash  CHAR(64)     NOT NULL,
    expires_at  DATETIME     NOT NULL,
    used_at     DATETIME     NULL,
    created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uq_resets_token (token_hash),
    KEY idx_resets_user (user_id),
    CONSTRAINT fk_resets_user FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- The demo admin has the demo password, and is only added next to the other demo accounts.
INSERT INTO users (full_name, email, password_hash, role, company, job_title)
SELECT 'Asha Gurung', 'admin@bizznalatics.com', password_hash, 'admin', 'Bizznalatics', 'Administrator'
FROM users WHERE email = 'jonathan@bizznalatics.com'
AND NOT EXISTS (SELECT 1 FROM (SELECT email FROM users) AS others WHERE email = 'admin@bizznalatics.com');
