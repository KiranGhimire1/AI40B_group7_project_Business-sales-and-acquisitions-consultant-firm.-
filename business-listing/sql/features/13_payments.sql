-- Test payments: what somebody pays for a consultation or as the advance of a deal. No wallet or card details are kept.
USE business_listing;

CREATE TABLE payments (
    id          INT UNSIGNED  NOT NULL AUTO_INCREMENT,
    reference   VARCHAR(20)   NOT NULL,
    payer_id    INT UNSIGNED  NOT NULL,
    payee_id    INT UNSIGNED  NOT NULL,
    deal_id     INT UNSIGNED  NULL,
    meeting_id  INT UNSIGNED  NULL,
    title       VARCHAR(160)  NOT NULL,
    amount      DECIMAL(15,2) NOT NULL,
    method      ENUM('esewa', 'khalti')            NOT NULL,
    status      ENUM('pending', 'paid', 'failed')  NOT NULL DEFAULT 'pending',
    created_at  TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    paid_at     TIMESTAMP     NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uq_payments_reference (reference),
    CONSTRAINT fk_payments_payer   FOREIGN KEY (payer_id)   REFERENCES users (id)    ON DELETE CASCADE,
    CONSTRAINT fk_payments_payee   FOREIGN KEY (payee_id)   REFERENCES users (id)    ON DELETE CASCADE,
    CONSTRAINT fk_payments_deal    FOREIGN KEY (deal_id)    REFERENCES deals (id)    ON DELETE SET NULL,
    CONSTRAINT fk_payments_meeting FOREIGN KEY (meeting_id) REFERENCES meetings (id) ON DELETE SET NULL,
    CONSTRAINT chk_payments_amount CHECK (amount > 0)
) ENGINE = InnoDB;
