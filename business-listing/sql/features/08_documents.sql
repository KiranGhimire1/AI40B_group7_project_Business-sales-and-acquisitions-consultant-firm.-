-- Private files of a listing. The content is encrypted before it is stored.
USE business_listing;

CREATE TABLE documents (
    id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    listing_id  INT UNSIGNED  NOT NULL,
    name        VARCHAR(150)  NOT NULL,
    category    ENUM('financial', 'tax', 'legal', 'operations', 'other') NOT NULL,
    audience    ENUM('nda', 'people', 'private') NOT NULL DEFAULT 'private',
    size        INT UNSIGNED  NOT NULL,
    iv          BINARY(16)    NOT NULL,
    seal        BINARY(32)    NOT NULL,
    content     MEDIUMBLOB    NOT NULL,
    created_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_documents_listing (listing_id),
    CONSTRAINT fk_documents_listing FOREIGN KEY (listing_id) REFERENCES listings (id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- The people who may open a document with the audience 'people'.
CREATE TABLE document_people (
    document_id  INT UNSIGNED NOT NULL,
    user_id      INT UNSIGNED NOT NULL,
    PRIMARY KEY (document_id, user_id),
    CONSTRAINT fk_docpeople_document FOREIGN KEY (document_id) REFERENCES documents (id) ON DELETE CASCADE,
    CONSTRAINT fk_docpeople_user     FOREIGN KEY (user_id)     REFERENCES users (id)     ON DELETE CASCADE
) ENGINE = InnoDB;

-- Who opened what. It has the name of the file and no link to it, so the log stays when the file is deleted.
CREATE TABLE document_log (
    id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    owner_id    INT UNSIGNED  NOT NULL,
    actor_id    INT UNSIGNED  NULL,
    name        VARCHAR(150)  NOT NULL,
    action      ENUM('uploaded', 'viewed', 'downloaded', 'denied', 'access', 'deleted') NOT NULL,
    ip_address  VARCHAR(45)   NULL,
    created_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_doclog_owner (owner_id, id),
    CONSTRAINT fk_doclog_owner FOREIGN KEY (owner_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_doclog_actor FOREIGN KEY (actor_id) REFERENCES users (id) ON DELETE SET NULL
) ENGINE = InnoDB;
